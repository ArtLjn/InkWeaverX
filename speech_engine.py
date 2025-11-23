import asyncio
import os
import subprocess
import threading
import hashlib
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor

import pyttsx3

try:
    import edge_tts
except ImportError:
    edge_tts = None
from config import SPEECH_RATE, SPEECH_VOLUME, VOICE_PROVIDER, EDGE_VOICE, EDGE_RATE, EDGE_PITCH

class SpeechEngine:
    """语音引擎类 - 线程安全版本"""
    
    def __init__(self):
        self.engine = None
        self.lock = threading.Lock()
        self.should_stop = False  # 停止标志
        self.current_process = None  # 当前播放进程
        self.stop_check_callback = None  # 外部停止检查回调
        self.current_voice = EDGE_VOICE  # 当前使用的声音
        # 音频缓存，避免重复合成相同内容
        self.audio_cache = {}
        # 创建缓存目录
        self.cache_dir = os.path.expanduser("~/.ai-model-reader/cache")
        os.makedirs(self.cache_dir, exist_ok=True)
        # 线程池用于并行处理
        self.executor = ThreadPoolExecutor(max_workers=2)
        self._init_engine()
    
    def set_voice(self, voice):
        """设置声音"""
        self.current_voice = voice
        print(f"切换声音为: {voice}")
    
    def _init_engine(self):
        """初始化语音引擎"""
        if VOICE_PROVIDER == 'pyttsx3':
            self.engine = pyttsx3.init()
            self._setup_voice()
            self._setup_properties()
        else:
            self.engine = None
    
    def _setup_voice(self):
        """设置中文语音"""
        voices = self.engine.getProperty('voices')
        
        # 查找中文语音（婷婷）
        chinese_voice = None
        for voice in voices:
            if '婷婷' in voice.name or 'Tingting' in voice.id:
                chinese_voice = voice
                break
        
        if chinese_voice:
            self.engine.setProperty('voice', chinese_voice.id)
            print(f"使用语音: {chinese_voice.name}")
        else:
            print("未找到中文语音，使用默认语音")
    
    def _setup_properties(self):
        """设置语音属性"""
        if VOICE_PROVIDER == 'pyttsx3' and self.engine:
            self.engine.setProperty('rate', SPEECH_RATE)
            self.engine.setProperty('volume', SPEECH_VOLUME)

    def _speak_fallback(self, text):
        """当 Edge-TTS 不可用或播放失败时，回退到 pyttsx3"""
        # 首先检查是否需要停止
        if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
            print("检测到停止信号，不执行回退播放")
            return
            
        if self.engine is None:
            try:
                self.engine = pyttsx3.init()
                self._setup_voice()
                self._setup_properties()
            except Exception as e:
                print(f"pyttsx3 初始化失败: {e}")
                return
        try:
            # 再次检查是否需要停止
            if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
                print("检测到停止信号，不执行回退播放")
                return
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"pyttsx3 播放失败: {e}")

    def _generate_audio_filename(self, text):
        """生成音频文件名，基于文本内容的哈希值"""
        # 创建包含文本、声音、语速和音调的哈希
        content = f"{text}|{self.current_voice}|{EDGE_RATE}|{EDGE_PITCH}"
        hash_object = hashlib.md5(content.encode('utf-8'))
        hash_hex = hash_object.hexdigest()
        return os.path.join(self.cache_dir, f"tts_{hash_hex}.mp3")
    
    def _split_text(self, text, chunk_size=200):
        """将文本分割成较小的块，以便更快开始播放"""
        # 按段落分割
        paragraphs = text.split('\n')
        chunks = []
        current_chunk = ""
        
        for paragraph in paragraphs:
            if paragraph.strip() == "":
                continue
            
            if len(current_chunk) + len(paragraph) <= chunk_size:
                current_chunk += paragraph + "\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                # 如果段落本身很长，进一步分割
                if len(paragraph) > chunk_size:
                    for i in range(0, len(paragraph), chunk_size):
                        chunks.append(paragraph[i:i+chunk_size])
                else:
                    chunks.append(paragraph)
                current_chunk = ""
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    async def _synthesize_audio_async(self, text, output_path):
        """异步合成音频"""
        try:
            # 验证输入文本
            if not text or len(text.strip()) == 0:
                print("空文本，跳过合成")
                return False
            
            # 使用当前声音
            print(f"尝试使用声音: {self.current_voice} 合成音频")
            comm = edge_tts.Communicate(text, self.current_voice, rate=EDGE_RATE, pitch=EDGE_PITCH)
            await comm.save(output_path)
            
            # 检查文件是否实际创建且非空
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                print(f"音频合成成功，文件大小: {os.path.getsize(output_path)} 字节")
                return True
            else:
                print("音频文件创建失败或为空")
                if os.path.exists(output_path):
                    os.remove(output_path)
                return False
                
        except Exception as e:
            print(f"音频合成异常: {type(e).__name__}: {e}")
            return False
    
    def _synthesize_audio(self, text, output_path):
        """同步合成音频"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(self._synthesize_audio_async(text, output_path))
            loop.close()
            return result
        except Exception as e:
            print(f"同步音频合成失败: {e}")
            return False
    
    def _play_audio(self, audio_path):
        """播放音频文件"""
        if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
            return False
        
        try:
            # 使用 Popen 以便可以中断
            self.current_process = subprocess.Popen(["afplay", audio_path])
            
            # 在播放过程中定期检查是否需要停止
            while self.current_process.poll() is None:
                if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
                    print("检测到停止信号，中断播放")
                    self.current_process.terminate()
                    return False
                threading.Event().wait(0.1)  # 每0.1秒检查一次
            
            self.current_process = None
            return True
        except Exception as e:
            print(f"afplay 播放失败: {e}")
            return False
    
    def _get_fallback_voice(self):
        """获取回退声音列表，当主声音失败时尝试"""
        # 常见的中文女声列表，按可靠性排序
        fallback_voices = [
            "zh-CN-XiaoxiaoNeural",  # 晓晓，最常用
            "zh-CN-XiaoyiNeural",    # 小依
            "zh-CN-YunxiNeural",     # 云希
            "zh-CN-YunxiaNeural",    # 云夏
        ]
        
        # 排除当前已使用的声音
        available_voices = [voice for voice in fallback_voices if voice != self.current_voice]
        return available_voices
    
    def _speak_edge(self, text):
        """使用 Edge-TTS 合成并播放，更自然的中文女声"""
        if edge_tts is None:
            print("未安装 edge-tts，自动回退到系统语音")
            self._speak_fallback(text)
            return
        
        # 检查是否需要停止
        if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
            return
        
        # 将文本分割成块，以便更快开始播放
        chunks = self._split_text(text)
        
        # 获取回退声音列表
        fallback_voices = self._get_fallback_voice()
        current_voice_index = 0
        original_voice = self.current_voice
        
        # 处理每个文本块
        for i, chunk in enumerate(chunks):
            if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
                break
            
            # 重置为原始声音
            self.current_voice = original_voice
            retry_count = 0
            max_retries = len(fallback_voices) + 1  # 原始声音 + 所有回退声音
            
            success = False
            while retry_count < max_retries and not success:
                # 检查缓存（使用当前声音计算缓存路径）
                audio_path = self._generate_audio_filename(chunk)
                
                # 如果缓存中没有，则合成
                if not os.path.exists(audio_path):
                    print(f"尝试第 {retry_count + 1}/{max_retries} 次合成，使用声音: {self.current_voice}")
                    success = self._synthesize_audio(chunk, audio_path)
                    
                    if not success and retry_count < len(fallback_voices):
                        # 尝试使用回退声音
                        next_voice = fallback_voices[retry_count]
                        print(f"当前声音合成失败，尝试使用回退声音: {next_voice}")
                        self.current_voice = next_voice
                else:
                    print(f"使用缓存的音频文件: {audio_path}")
                    success = True
                
                retry_count += 1
            
            if success:
                # 播放音频
                play_success = self._play_audio(audio_path)
                if not play_success:
                    print("音频播放失败")
            else:
                print(f"所有声音尝试均失败，跳过当前块 '{chunk[:20]}...'")
                # 尝试直接使用系统语音回退
                if i == 0:  # 只有在第一个块失败时才回退到系统语音
                    print("所有Edge-TTS尝试失败，回退到系统语音")
                    self._speak_fallback(text)
                    return
            
            # 如果是最后一个块，结束循环
            if i == len(chunks) - 1:
                break
        
        # 确保恢复原始声音
        self.current_voice = original_voice
    
    def speak(self, text, stop_check_callback=None):
        """
        朗读文本 - 线程安全
        
        Args:
            text: 要朗读的文本
            stop_check_callback: 可选的回调函数，返回True时停止播放
        """
        if not text or not text.strip():
            return
            
        self.should_stop = False  # 重置停止标志
        self.stop_check_callback = stop_check_callback
        
        try:
            if VOICE_PROVIDER == 'edge':
                self._speak_edge(text)
            else:
                # 检查是否需要停止
                if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
                    return
                
                # 使用系统语音引擎时也进行分块处理
                chunks = self._split_text(text, chunk_size=500)
                for chunk in chunks:
                    if self.should_stop or (self.stop_check_callback and self.stop_check_callback()):
                        break
                    
                    # 避免在每次块处理后重建语音引擎
                    if self.engine is None:
                        try:
                            self.engine = pyttsx3.init()
                            self._setup_voice()
                            self._setup_properties()
                        except Exception as e:
                            print(f"pyttsx3 初始化失败: {e}")
                            return
                    
                    try:
                        self.engine.say(chunk)
                        self.engine.runAndWait()
                    except Exception as e:
                        print(f"pyttsx3 播放失败: {e}")
                        return
        except Exception as e:
            print(f"朗读错误: {e}")
            # 在调用回退方案前检查是否需要停止
            if VOICE_PROVIDER == 'edge' and not self.should_stop and not (self.stop_check_callback and self.stop_check_callback()):
                self._speak_fallback(text)
        finally:
            self.stop_check_callback = None
            
    def __del__(self):
        """清理资源"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)
            
        # 清理临时进程
        self.stop()
    
    def stop(self):
        """停止当前播放"""
        self.should_stop = True
        if self.current_process:
            try:
                self.current_process.terminate()
                self.current_process.wait(timeout=1)
            except Exception as e:
                print(f"停止播放失败: {e}")
                try:
                    self.current_process.kill()
                except Exception:
                    pass
            self.current_process = None
        
        # 对于pyttsx3引擎，尝试中断正在进行的播放
        if VOICE_PROVIDER == 'pyttsx3' and self.engine:
            try:
                self.engine.stop()  # 停止pyttsx3的朗读队列
            except Exception as e:
                print(f"停止pyttsx3播放失败: {e}")
