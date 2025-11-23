from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import threading
import time

from config import CHAPTER_OUTPUT_DIR, CHAPTER_PROMPTS, SERVER_HOST, SERVER_PORT, CHAPTER_PROMPT_TEMPLATE, CHAPTER_TITLES_PROMPT, DEFAULT_CHAPTER_LENGTH
from speech_engine import SpeechEngine
from ollama_client import OllamaClient
from book_manager import BookManager

app = FastAPI(title="在线小说听书助手 API")

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

speech_engine = SpeechEngine()
ollama_client = OllamaClient()
book_manager = BookManager()

# 全局状态管理
class AppState:
    def __init__(self):
        self.is_playing = False
        self.is_paused = False
        self.current_chapter = None
        self.current_book = None  # 当前选中的书籍
        self.generating_chapters = set()
        self.generation_progress = {}
        # 听书倒计时状态
        self.countdown_active = False
        self.countdown_end_time = None
        self.countdown_book = None
        self.auto_play_thread = None
        
state = AppState()

class ChapterItem(BaseModel):
    index: int
    filename: str
    path: str
    size: int
    title: str
    is_generated: bool

class PlaybackStatus(BaseModel):
    is_playing: bool
    is_paused: bool
    current_chapter: Optional[int]
    
class GenerationStatus(BaseModel):
    is_generating: bool
    chapters_in_progress: List[int]
    progress: dict

class BookInfo(BaseModel):
    name: str
    theme: str
    description: Optional[str] = None  # 详细描述，帮助AI理解
    chapter_count: int  # 章节数量改为必填

class BookItem(BaseModel):
    name: str
    theme: str
    description: Optional[str] = None
    created_at: str
    chapter_count: int
    generated_chapters: int


def _list_chapters() -> List[ChapterItem]:
    os.makedirs(CHAPTER_OUTPUT_DIR, exist_ok=True)
    items: List[ChapterItem] = []
    
    # 遍历所有可能的章节
    for idx in range(1, len(CHAPTER_PROMPTS) + 1):
        filename = f"chapter_{idx:02d}.txt"
        path = os.path.join(CHAPTER_OUTPUT_DIR, filename)
        is_generated = os.path.exists(path)
        size = os.path.getsize(path) if is_generated else 0
        
        # 从提示词中提取标题
        prompt = CHAPTER_PROMPTS[idx - 1]
        title = prompt.split("：")[0] if "：" in prompt else f"第{idx}章"
        
        items.append(ChapterItem(
            index=idx,
            filename=filename,
            path=path,
            size=size,
            title=title,
            is_generated=is_generated
        ))
    
    return items


def _save_chapter(index: int, text: str) -> str:
    os.makedirs(CHAPTER_OUTPUT_DIR, exist_ok=True)
    path = os.path.join(CHAPTER_OUTPUT_DIR, f"chapter_{index:02d}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path

@app.get("/")
def read_root():
    """返回前端页面"""
    return FileResponse("static/index.html")

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/api/chapters", response_model=List[ChapterItem])
def get_chapters():
    """获取所有章节列表"""
    return _list_chapters()

@app.get("/api/status/playback", response_model=PlaybackStatus)
def get_playback_status():
    """获取播放状态"""
    return PlaybackStatus(
        is_playing=state.is_playing,
        is_paused=state.is_paused,
        current_chapter=state.current_chapter
    )

@app.get("/api/status/generation", response_model=GenerationStatus)
def get_generation_status():
    """获取生成状态"""
    return GenerationStatus(
        is_generating=len(state.generating_chapters) > 0,
        chapters_in_progress=list(state.generating_chapters),
        progress=state.generation_progress
    )


@app.post("/api/chapters/{index}/read")
def read_chapter(index: int):
    """朗读指定章节"""
    if state.is_playing and not state.is_paused:
        raise HTTPException(status_code=400, detail="已有章节正在播放，请先停止")
    
    path = os.path.join(CHAPTER_OUTPUT_DIR, f"chapter_{index:02d}.txt")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"章节{index}未生成，请先生成章节")
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        if not text.strip():
            raise HTTPException(status_code=400, detail=f"章节{index}内容为空")

        def _job(t: str, idx: int):
            try:
                state.is_playing = True
                state.is_paused = False
                state.current_chapter = idx
                speech_engine.speak(t)
            except Exception as e:
                print(f"朗读线程错误: {e}")
            finally:
                state.is_playing = False
                state.current_chapter = None
                
        threading.Thread(target=_job, args=(text, index), daemon=True).start()
        return {"status": "reading", "index": index}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/playback/stop")
def stop_playback():
    """停止播放"""
    # 立即停止语音引擎
    speech_engine.stop()
    
    # 如果有倒计时正在运行，也停止它
    if state.countdown_active:
        print("停止播放：同时停止倒计时")
        state.countdown_active = False
        state.countdown_end_time = None
        state.countdown_book = None
    
    # 更新状态
    state.is_playing = False
    state.is_paused = False
    state.current_chapter = None
    state.current_book = None
    
    return {"status": "stopped"}

@app.post("/api/voice/set")
def set_voice(voice: str):
    """设置声音"""
    try:
        speech_engine.set_voice(voice)
        return {"status": "success", "voice": voice}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ================== 听书历史记录 API ==================

@app.get("/api/history/listening")
def get_listening_history(limit: int = 20):
    """获取听书历史记录"""
    try:
        records = book_manager.get_listening_history(limit)
        return {"records": records, "count": len(records)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/history/add")
def add_history_record(book_name: str, chapter_index: int, chapter_title: str, duration_seconds: int = 0):
    """添加听书记录"""
    try:
        book_manager.add_listening_record(book_name, chapter_index, chapter_title, duration_seconds)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/history/book/{book_name}/statistics")
def get_book_stats(book_name: str):
    """获取指定书籍的统计数据"""
    try:
        stats = book_manager.get_book_statistics(book_name)
        if not stats:
            return {"message": "暂无数据"}
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/history/book/{book_name}/last-position")
def get_last_position(book_name: str):
    """获取最后听书位置"""
    try:
        position = book_manager.get_last_position(book_name)
        if not position:
            return {"message": "暂无记录"}
        return position
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/history/clear")
def clear_history():
    """清空历史记录"""
    try:
        book_manager.clear_history()
        return {"status": "success", "message": "历史记录已清空"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chapters/{index}/content")
def get_chapter_content(index: int):
    """获取章节内容"""
    path = os.path.join(CHAPTER_OUTPUT_DIR, f"chapter_{index:02d}.txt")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"章节{index}未生成")
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        return {"index": index, "content": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chapters/{index}/generate")
def generate_chapter(index: int):
    """生成指定章节"""
    if index < 1 or index > len(CHAPTER_PROMPTS):
        raise HTTPException(status_code=400, detail=f"章节索引超出范围: 1..{len(CHAPTER_PROMPTS)}")
    
    if index in state.generating_chapters:
        raise HTTPException(status_code=400, detail=f"章节{index}正在生成中")
    
    def _job(idx: int):
        try:
            state.generating_chapters.add(idx)
            state.generation_progress[idx] = "正在生成..."
            
            prompt = CHAPTER_PROMPTS[idx - 1]
            text = ollama_client.generate_streaming(prompt)
            
            if text and text.strip():
                path = _save_chapter(idx, text)
                state.generation_progress[idx] = "完成"
            else:
                state.generation_progress[idx] = "失败"
        except Exception as e:
            print(f"生成章节{idx}失败: {e}")
            state.generation_progress[idx] = f"失败: {str(e)}"
        finally:
            state.generating_chapters.discard(idx)
            # 5秒后清除进度信息
            time.sleep(5)
            state.generation_progress.pop(idx, None)
    
    threading.Thread(target=_job, args=(index,), daemon=True).start()
    return {"status": "generating", "index": index}

@app.post("/api/chapters/generate_all")
def generate_all():
    """批量生成所有章节"""
    def _job():
        for idx in range(1, len(CHAPTER_PROMPTS) + 1):
            # 跳过已生成的章节
            path = os.path.join(CHAPTER_OUTPUT_DIR, f"chapter_{idx:02d}.txt")
            if os.path.exists(path):
                continue
                
            try:
                state.generating_chapters.add(idx)
                state.generation_progress[idx] = "正在生成..."
                
                prompt = CHAPTER_PROMPTS[idx - 1]
                text = ollama_client.generate_streaming(prompt)
                
                if text and text.strip():
                    _save_chapter(idx, text)
                    state.generation_progress[idx] = "完成"
                else:
                    state.generation_progress[idx] = "失败"
            except Exception as e:
                print(f"生成章节{idx}失败: {e}")
                state.generation_progress[idx] = f"失败: {str(e)}"
            finally:
                state.generating_chapters.discard(idx)
                time.sleep(2)
    
    threading.Thread(target=_job, daemon=True).start()
    return {"status": "generating", "total": len(CHAPTER_PROMPTS)}

# ================== 书籍管理 API ==================

@app.get("/api/books", response_model=List[BookItem])
def get_books():
    """获取所有书籍列表"""
    return book_manager.list_books()

@app.post("/api/books")
def create_book(book_info: BookInfo):
    """创建新书籍"""
    try:
        result = book_manager.create_book(
            book_name=book_info.name,
            theme=book_info.theme,
            description=book_info.description,
            chapter_count=book_info.chapter_count
        )
        return {"status": "created", "book": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/books/{book_name}")
def get_book_detail(book_name: str):
    """获取书籍详情"""
    info = book_manager.get_book_info(book_name)
    if not info:
        raise HTTPException(status_code=404, detail=f"书籍不存在: {book_name}")
    return info

@app.delete("/api/books/{book_name}")
def delete_book(book_name: str):
    """删除书籍"""
    success = book_manager.delete_book(book_name)
    if success:
        return {"status": "deleted", "book_name": book_name}
    else:
        raise HTTPException(status_code=404, detail=f"书籍不存在: {book_name}")

@app.post("/api/books/{book_name}/generate_chapter_titles")
def generate_chapter_titles(book_name: str):
    """为书籍自动生成章节标题"""
    info = book_manager.get_book_info(book_name)
    if not info:
        raise HTTPException(status_code=404, detail=f"书籍不存在: {book_name}")
    
    try:
        # 使用 AI 生成章节标题
        description_part = ""
        if info.get('description'):
            description_part = f"- 详细描述：{info['description']}"
        
        prompt = CHAPTER_TITLES_PROMPT.format(
            book_name=info['name'],
            theme=info['theme'],
            chapter_count=info['chapter_count'],
            description_part=description_part
        )
        
        print(f"生成章节标题中...")
        titles_text = ollama_client.generate_streaming(prompt)
        
        # 解析生成的标题
        titles = []
        if titles_text:
            lines = titles_text.strip().split('\n')
            for i, line in enumerate(lines, 1):
                line = line.strip()
                if line and i <= info['chapter_count']:
                    # 如果没有“第X章”前缀，自动添加
                    if not line.startswith('第'):
                        line = f"第{i}章：{line}"
                    titles.append(line)
        
        # 如果生成的标题不够，补充默认标题
        while len(titles) < info['chapter_count']:
            titles.append(f"第{len(titles)+1}章")
        
        # 只保留指定数量的标题
        titles = titles[:info['chapter_count']]
        
        # 更新书籍信息，保存章节标题
        chapters = []
        for i, title in enumerate(titles, 1):
            chapters.append({
                "index": i,
                "title": title,
                "generated": False,
                "word_count": 0
            })
        
        info['chapters'] = chapters
        book_manager._save_book_info(book_name, info)
        
        return {
            "status": "success",
            "titles": titles,
            "count": len(titles)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/books/{book_name}/select")
def select_book(book_name: str):
    """选择当前书籍"""
    info = book_manager.get_book_info(book_name)
    if not info:
        raise HTTPException(status_code=404, detail=f"书籍不存在: {book_name}")
    state.current_book = book_name
    return {"status": "selected", "book_name": book_name}

@app.get("/api/books/{book_name}/chapters")
def get_book_chapters(book_name: str):
    """获取书籍的章节列表"""
    info = book_manager.get_book_info(book_name)
    if not info:
        raise HTTPException(status_code=404, detail=f"书籍不存在: {book_name}")
    
    chapters = []
    for i in range(1, info['chapter_count'] + 1):
        content = book_manager.get_chapter_content(book_name, i)
        is_generated = content is not None
        
        # 从书籍信息中查找章节信息
        chapter_info = None
        for ch in info.get('chapters', []):
            if ch['index'] == i:
                chapter_info = ch
                break
        
        chapters.append({
            "index": i,
            "title": chapter_info['title'] if chapter_info else f"第{i}章",
            "is_generated": is_generated,
            "word_count": chapter_info.get('word_count', 0) if chapter_info else 0,
            "target_length": DEFAULT_CHAPTER_LENGTH  # 使用默认值
        })
    
    return {"book_name": book_name, "chapters": chapters}

@app.post("/api/books/{book_name}/chapters/{index}/generate")
def generate_book_chapter(book_name: str, index: int, title: Optional[str] = None):
    """为指定书籍生成章节"""
    info = book_manager.get_book_info(book_name)
    if not info:
        raise HTTPException(status_code=404, detail=f"书籍不存在: {book_name}")
    
    if index < 1 or index > info['chapter_count']:
        raise HTTPException(status_code=400, detail=f"章节索引超出范围: 1..{info['chapter_count']}")
    
    chapter_key = f"{book_name}_{index}"
    if chapter_key in state.generating_chapters:
        raise HTTPException(status_code=400, detail=f"章节{index}正在生成中")
    
    def _job(bk_name: str, idx: int, ch_title: str):
        try:
            state.generating_chapters.add(f"{bk_name}_{idx}")
            state.generation_progress[f"{bk_name}_{idx}"] = "正在生成..."
            
            # 添加描述部分
            description_part = ""
            if info.get('description'):
                description_part = f"书籍背景：{info['description']}\n"
            
            # 使用模板生成提示词
            prompt = CHAPTER_PROMPT_TEMPLATE.format(
                theme=info['theme'],
                index=idx,
                title=ch_title,
                length=DEFAULT_CHAPTER_LENGTH,  # 使用默认值
                description_part=description_part
            )
            
            # 传入章节标题，只输出标题和开始/结束信息，不输出文章内容
            text = ollama_client.generate_streaming(prompt, silent=True, chapter_title=ch_title)
            
            if text and text.strip():
                book_manager.save_chapter(bk_name, idx, ch_title, text)
                state.generation_progress[f"{bk_name}_{idx}"] = "完成"
            else:
                state.generation_progress[f"{bk_name}_{idx}"] = "失败"
        except Exception as e:
            print(f"生成章节{idx}失败: {e}")
            state.generation_progress[f"{bk_name}_{idx}"] = f"失败: {str(e)}"
        finally:
            state.generating_chapters.discard(f"{bk_name}_{idx}")
            time.sleep(5)
            state.generation_progress.pop(f"{bk_name}_{idx}", None)
    
    chapter_title = title if title else f"第{index}章"
    threading.Thread(target=_job, args=(book_name, index, chapter_title), daemon=True).start()
    return {"status": "generating", "book_name": book_name, "index": index}

@app.post("/api/books/{book_name}/chapters/{index}/read")
def read_book_chapter(book_name: str, index: int):
    """朗读书籍的指定章节"""
    if state.is_playing and not state.is_paused:
        raise HTTPException(status_code=400, detail="已有章节正在播放，请先停止")
    
    # 如果有倒计时正在运行，先停止它
    if state.countdown_active:
        print(f"单独播放章节：停止倒计时")
        state.countdown_active = False
        state.countdown_end_time = None
        state.countdown_book = None
    
    content = book_manager.get_chapter_content(book_name, index)
    if not content:
        raise HTTPException(status_code=404, detail=f"章节{index}未生成，请先生成章节")
    
    # 获取章节信息
    info = book_manager.get_book_info(book_name)
    chapters = info.get('chapters', []) if info else []
    chapter_title = f"第{index}章"
    for ch in chapters:
        if ch['index'] == index:
            chapter_title = ch.get('title', f"第{index}章")
            break
    
    def _job(t: str, idx: int, bk_name: str, ch_title: str):
        import time
        start_time = time.time()
        try:
            state.is_playing = True
            state.is_paused = False
            state.current_chapter = idx
            state.current_book = bk_name
            speech_engine.speak(t)
        except Exception as e:
            print(f"朗读线程错误: {e}")
        finally:
            # 记录听书历史
            duration = int(time.time() - start_time)
            try:
                book_manager.add_listening_record(bk_name, idx, ch_title, duration)
                print(f"已记录听书历史: {bk_name} - {ch_title} (时长: {duration}秒)")
            except Exception as e:
                print(f"记录历史失败: {e}")
            
            state.is_playing = False
            state.current_chapter = None
            state.current_book = None
    
    threading.Thread(target=_job, args=(content, index, book_name, chapter_title), daemon=True).start()
    return {"status": "reading", "book_name": book_name, "index": index}

@app.get("/api/books/{book_name}/chapters/{index}/content")
def get_book_chapter_content(book_name: str, index: int):
    """获取书籍章节内容"""
    content = book_manager.get_chapter_content(book_name, index)
    if not content:
        raise HTTPException(status_code=404, detail=f"章节{index}未生成")
    return {"book_name": book_name, "index": index, "content": content}

# ================== 听书倒计时 API ==================

@app.post("/api/countdown/start")
def start_countdown(book_name: str, duration_minutes: int):
    """启动听书倒计时"""
    import datetime as dt
    
    info = book_manager.get_book_info(book_name)
    if not info:
        raise HTTPException(status_code=404, detail=f"书籍不存在: {book_name}")
    
    if state.countdown_active:
        raise HTTPException(status_code=400, detail="已有倒计时正在进行")
    
    # 设置倒计时状态
    state.countdown_active = True
    state.countdown_end_time = dt.datetime.now() + dt.timedelta(minutes=duration_minutes)
    state.countdown_book = book_name
    
    # 启动自动播放线程
    def auto_play_chapters():
        try:
            # 尝试获取上次听到的章节位置
            last_position = book_manager.get_last_position(book_name)
            if last_position and 'chapter_index' in last_position:
                chapter_index = last_position['chapter_index']
                print(f"从上次听到的章节继续：第{chapter_index}章")
            else:
                chapter_index = 1
                print("未找到上次听书记录，从第1章开始播放")
            while state.countdown_active and dt.datetime.now() < state.countdown_end_time:
                # 检查是否超时（在播放前检查）
                if dt.datetime.now() >= state.countdown_end_time:
                    print("倒计时结束，停止播放")
                    break
                
                # 检查是否还有章节
                if chapter_index > info['chapter_count']:
                    print(f"所有章节已播放完毕")
                    break
                
                # 检查章节是否已生成
                content = book_manager.get_chapter_content(book_name, chapter_index)
                if not content:
                    print(f"第{chapter_index}章未生成，跳过")
                    chapter_index += 1
                    time.sleep(1)  # 短暂等待后继续检查下一章
                    continue
                
                # 播放章节前再次检查倒计时
                if not state.countdown_active or dt.datetime.now() >= state.countdown_end_time:
                    print("倒计时结束或已停止，停止播放")
                    break
                
                # 获取章节标题
                chapters = info.get('chapters', [])
                chapter_title = f"第{chapter_index}章"
                for ch in chapters:
                    if ch['index'] == chapter_index:
                        chapter_title = ch.get('title', f"第{chapter_index}章")
                        break
                
                # 播放章节
                print(f"开始播放第{chapter_index}章")
                state.is_playing = True
                state.current_chapter = chapter_index
                state.current_book = book_name
                
                # 记录开始时间
                import time as time_module
                start_time = time_module.time()
                
                # 定义停止检查回调：检查倒计时是否结束
                def should_stop_playback():
                    import datetime as dt
                    return not state.countdown_active or dt.datetime.now() >= state.countdown_end_time
                
                # 在speak中检查倒计时状态
                speech_engine.speak(content, stop_check_callback=should_stop_playback)
                
                # 记录听书历史
                duration = int(time_module.time() - start_time)
                try:
                    book_manager.add_listening_record(book_name, chapter_index, chapter_title, duration)
                    print(f"已记录听书历史: {book_name} - {chapter_title} (时长: {duration}秒)")
                except Exception as e:
                    print(f"记录历史失败: {e}")
                
                # 检查是否因为倒计时结束而需要停止
                if not state.countdown_active:
                    print("倒计时已停止")
                    break
                
                state.is_playing = False
                state.current_chapter = None
                
                chapter_index += 1
            
        except Exception as e:
            print(f"自动播放错误: {e}")
        finally:
            # 确保停止当前播放
            if state.is_playing:
                speech_engine.stop()
            state.countdown_active = False
            state.countdown_end_time = None
            state.countdown_book = None
            state.is_playing = False
            state.current_chapter = None
            state.current_book = None
            print("倒计时播放已完全停止")
    
    state.auto_play_thread = threading.Thread(target=auto_play_chapters, daemon=True)
    state.auto_play_thread.start()
    
    return {
        "status": "started",
        "book_name": book_name,
        "duration_minutes": duration_minutes,
        "end_time": state.countdown_end_time.isoformat()
    }

@app.post("/api/countdown/stop")
def stop_countdown():
    """停止听书倒计时"""
    if not state.countdown_active:
        raise HTTPException(status_code=400, detail="没有正在进行的倒计时")
    
    state.countdown_active = False
    state.countdown_end_time = None
    state.countdown_book = None
    speech_engine.stop()
    state.is_playing = False
    state.current_chapter = None
    
    return {"status": "stopped"}

@app.get("/api/countdown/status")
def get_countdown_status():
    """获取倒计时状态"""
    import datetime as dt
    
    if state.countdown_active and state.countdown_end_time:
        remaining_seconds = int((state.countdown_end_time - dt.datetime.now()).total_seconds())
        return {
            "active": True,
            "book_name": state.countdown_book,
            "end_time": state.countdown_end_time.isoformat(),
            "remaining_seconds": max(0, remaining_seconds),
            "current_chapter": state.current_chapter
        }
    else:
        return {
            "active": False,
            "book_name": None,
            "end_time": None,
            "remaining_seconds": 0,
            "current_chapter": None
        }

if __name__ == "__main__":
    import uvicorn
    print(f"🎧 在线小说听书助手启动中...")
    print(f"📡 服务地址: http://{SERVER_HOST}:{SERVER_PORT}")
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
