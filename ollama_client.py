import requests
import json
from config import OLLAMA_API_URL, MODEL_NAME, SYSTEM_PROMPT

class OllamaClient:
    """Ollama API 客户端"""
    
    def __init__(self):
        self.api_url = OLLAMA_API_URL
        self.model_name = MODEL_NAME
    
    def generate_streaming(self, prompt, callback=None, silent=False, chapter_title=None):
        """
        流式生成内容
        
        Args:
            prompt: 用户输入的提示词
            callback: 处理每个文本片段的回调函数
            silent: 是否静默模式（不输出内容）
            chapter_title: 章节标题（用于显示）
        
        Returns:
            完整的生成文本，如果失败则返回 None
        """
        # 将系统提示词与用户提示词组合
        full_prompt = f"{SYSTEM_PROMPT}\n\n用户问题：{prompt}\n\n请用中文回答："
        
        payload = {
            "model": self.model_name,
            "prompt": full_prompt,
            "stream": True
        }
        
        try:
            # 如果是章节生成，输出开始信息
            if chapter_title:
                print(f"\n{'='*60}")
                print(f"开始生成: {chapter_title}")
                print(f"{'='*60}")
            
            response = requests.post(self.api_url, json=payload, stream=True)
            response.raise_for_status()
            
            full_text = ""
            sentence_buffer = ""
            
            for line in response.iter_lines():
                if line:
                    try:
                        json_response = json.loads(line)
                        if 'response' in json_response:
                            chunk = json_response['response']
                            full_text += chunk
                            sentence_buffer += chunk
                            
                            # 只在非静默模式下输出
                            if not silent:
                                print(chunk, end='', flush=True)
                            
                            # 当遇到句子结束符时，触发回调
                            if any(punct in chunk for punct in ['。', '！', '？', '.', '!', '?', '\n']):
                                if callback and sentence_buffer.strip():
                                    callback(sentence_buffer.strip())
                                    sentence_buffer = ""
                        
                        # 检查是否完成
                        if json_response.get('done', False):
                            if callback and sentence_buffer.strip():
                                callback(sentence_buffer.strip())
                            break
                            
                    except json.JSONDecodeError:
                        continue
            
            # 如果是章节生成，输出完成信息
            if chapter_title:
                print(f"\n{'='*60}")
                print(f"完成生成: {chapter_title} (共{len(full_text)}字)")
                print(f"{'='*60}\n")
            elif not silent:
                print("\n" + "-" * 50)
                print("\n生成完成！")
            
            return full_text
            
        except requests.exceptions.RequestException as e:
            print(f"错误: 无法连接到Ollama服务: {e}")
            print("请确保Ollama正在运行 (ollama serve)")
            return None
