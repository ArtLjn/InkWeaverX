import os
import json
from typing import List, Dict, Optional
from datetime import datetime
from config import BOOKS_BASE_DIR, AVERAGE_READING_SPEED, DEFAULT_CHAPTER_LENGTH, DEFAULT_LISTENING_DURATION

class BookManager:
    """书籍管理器 - 负责书籍的创建、管理和章节规划"""
    
    def __init__(self):
        self.books_dir = BOOKS_BASE_DIR
        self.history_file = os.path.join(self.books_dir, "listening_history.json")
        os.makedirs(self.books_dir, exist_ok=True)
        self._init_history()
    
    def create_book(self, book_name: str, theme: str, description: Optional[str] = None, chapter_count: Optional[int] = None) -> Dict:
        """
        创建新书籍项目
        
        Args:
            book_name: 书籍名称
            theme: 书籍主题
            description: 详细描述（可选）
            chapter_count: 章节数量（必填）
        
        Returns:
            书籍信息字典
        """
        # 创建书籍目录
        book_dir = os.path.join(self.books_dir, book_name)
        os.makedirs(book_dir, exist_ok=True)
        
        # 如果未指定章节数量，默认为10章
        final_chapter_count = chapter_count if chapter_count and chapter_count > 0 else 10
        
        # 创建书籍元数据
        book_info = {
            "name": book_name,
            "theme": theme,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "chapter_count": final_chapter_count,
            "chapters": []
        }
        
        # 保存元数据
        self._save_book_info(book_name, book_info)
        
        return book_info
    
    def get_book_info(self, book_name: str) -> Optional[Dict]:
        """获取书籍信息"""
        info_path = os.path.join(self.books_dir, book_name, "book_info.json")
        if not os.path.exists(info_path):
            return None
        
        try:
            with open(info_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"读取书籍信息失败: {e}")
            return None
    
    def list_books(self) -> List[Dict]:
        """列出所有书籍"""
        books = []
        if not os.path.exists(self.books_dir):
            return books
        
        for name in os.listdir(self.books_dir):
            book_dir = os.path.join(self.books_dir, name)
            if os.path.isdir(book_dir):
                info = self.get_book_info(name)
                if info:
                    # 统计已生成章节数
                    generated_count = len([c for c in info.get("chapters", []) if c.get("generated", False)])
                    info["generated_chapters"] = generated_count
                    books.append(info)
        
        return sorted(books, key=lambda x: x.get("created_at", ""), reverse=True)
    
    def save_chapter(self, book_name: str, chapter_index: int, title: str, content: str) -> str:
        """保存章节内容"""
        book_dir = os.path.join(self.books_dir, book_name)
        os.makedirs(book_dir, exist_ok=True)
        
        # 保存章节文件
        chapter_path = os.path.join(book_dir, f"chapter_{chapter_index:02d}.txt")
        with open(chapter_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        # 更新书籍元数据
        info = self.get_book_info(book_name)
        if info:
            # 更新章节列表
            chapters = info.get("chapters", [])
            chapter_exists = False
            for ch in chapters:
                if ch["index"] == chapter_index:
                    ch["generated"] = True
                    ch["title"] = title
                    ch["word_count"] = len(content)
                    ch["updated_at"] = datetime.now().isoformat()
                    chapter_exists = True
                    break
            
            if not chapter_exists:
                chapters.append({
                    "index": chapter_index,
                    "title": title,
                    "generated": True,
                    "word_count": len(content),
                    "updated_at": datetime.now().isoformat()
                })
            
            info["chapters"] = sorted(chapters, key=lambda x: x["index"])
            self._save_book_info(book_name, info)
        
        return chapter_path
    
    def get_chapter_content(self, book_name: str, chapter_index: int) -> Optional[str]:
        """获取章节内容"""
        chapter_path = os.path.join(self.books_dir, book_name, f"chapter_{chapter_index:02d}.txt")
        if not os.path.exists(chapter_path):
            return None
        
        try:
            with open(chapter_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            print(f"读取章节内容失败: {e}")
            return None
    
    def delete_book(self, book_name: str) -> bool:
        """删除书籍"""
        import shutil
        book_dir = os.path.join(self.books_dir, book_name)
        if os.path.exists(book_dir):
            try:
                shutil.rmtree(book_dir)
                return True
            except Exception as e:
                print(f"删除书籍失败: {e}")
                return False
        return False
    
    def generate_chapter_plan(self, book_name: str) -> List[Dict]:
        """
        生成章节规划
        根据书籍信息自动规划章节
        """
        info = self.get_book_info(book_name)
        if not info:
            return []
        
        chapter_count = info["chapter_count"]
        theme = info["theme"]
        words_per_chapter = info["words_per_chapter"]
        
        # 生成章节标题建议
        chapter_plan = []
        for i in range(1, chapter_count + 1):
            chapter_plan.append({
                "index": i,
                "title": f"第{i}章",
                "theme": theme,
                "target_length": words_per_chapter,
                "generated": False
            })
        
        return chapter_plan
    
    def _save_book_info(self, book_name: str, info: Dict):
        """保存书籍元数据"""
        info_path = os.path.join(self.books_dir, book_name, "book_info.json")
        with open(info_path, "w", encoding="utf-8") as f:
            json.dump(info, f, ensure_ascii=False, indent=2)
    
    # ================== 听书历史记录 ==================
    
    def _init_history(self):
        """初始化历史记录文件"""
        if not os.path.exists(self.history_file):
            self._save_history({"records": [], "statistics": {}})
    
    def _load_history(self) -> Dict:
        """加载历史记录"""
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"读取历史记录失败: {e}")
            return {"records": [], "statistics": {}}
    
    def _save_history(self, history: Dict):
        """保存历史记录"""
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    
    def add_listening_record(self, book_name: str, chapter_index: int, chapter_title: str, duration_seconds: int = 0):
        """
        添加听书记录
        
        Args:
            book_name: 书籍名称
            chapter_index: 章节索引
            chapter_title: 章节标题
            duration_seconds: 听书时长（秒）
        """
        history = self._load_history()
        
        record = {
            "book_name": book_name,
            "chapter_index": chapter_index,
            "chapter_title": chapter_title,
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": duration_seconds
        }
        
        # 添加到记录列表
        history["records"].insert(0, record)  # 最新的在最前面
        
        # 限制历史记录数量（保留最近100条）
        if len(history["records"]) > 100:
            history["records"] = history["records"][:100]
        
        # 更新统计数据
        self._update_statistics(history, book_name, chapter_index, duration_seconds)
        
        self._save_history(history)
    
    def _update_statistics(self, history: Dict, book_name: str, chapter_index: int, duration_seconds: int):
        """更新统计数据"""
        stats = history.get("statistics", {})
        
        # 全局统计
        if "total" not in stats:
            stats["total"] = {"total_duration": 0, "total_chapters": 0}
        stats["total"]["total_duration"] += duration_seconds
        stats["total"]["total_chapters"] += 1
        
        # 按书籍统计
        if book_name not in stats:
            stats[book_name] = {
                "total_duration": 0,
                "chapters_listened": [],
                "last_listened_at": None
            }
        
        stats[book_name]["total_duration"] += duration_seconds
        stats[book_name]["last_listened_at"] = datetime.now().isoformat()
        
        # 更新已听章节列表
        if chapter_index not in stats[book_name]["chapters_listened"]:
            stats[book_name]["chapters_listened"].append(chapter_index)
        
        history["statistics"] = stats
    
    def get_listening_history(self, limit: int = 20) -> List[Dict]:
        """
        获取听书历史记录
        
        Args:
            limit: 返回数量限制
        
        Returns:
            历史记录列表
        """
        history = self._load_history()
        return history.get("records", [])[:limit]
    
    def get_book_statistics(self, book_name: str) -> Optional[Dict]:
        """
        获取指定书籍的统计数据
        
        Args:
            book_name: 书籍名称
        
        Returns:
            统计数据
        """
        history = self._load_history()
        stats = history.get("statistics", {}).get(book_name)
        if stats:
            # 计算格式化时长
            duration = stats.get("total_duration", 0)
            hours = duration // 3600
            minutes = (duration % 3600) // 60
            stats["formatted_duration"] = f"{hours}小时{minutes}分钟" if hours > 0 else f"{minutes}分钟"
            stats["chapters_count"] = len(stats.get("chapters_listened", []))
        return stats
    
    def get_last_position(self, book_name: str) -> Optional[Dict]:
        """
        获取指定书籍的最后听书位置
        
        Args:
            book_name: 书籍名称
        
        Returns:
            最后听书位置信息
        """
        history = self._load_history()
        for record in history.get("records", []):
            if record["book_name"] == book_name:
                return {
                    "chapter_index": record["chapter_index"],
                    "chapter_title": record["chapter_title"],
                    "timestamp": record["timestamp"]
                }
        return None
    
    def clear_history(self):
        """清空历史记录"""
        self._save_history({"records": [], "statistics": {}})
