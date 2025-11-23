from speech_engine import SpeechEngine
from ollama_client import OllamaClient
from config import MODEL_NAME, CHAPTER_PROMPTS, CHAPTER_OUTPUT_DIR
import threading
import queue
import os

# 初始化组件
speech_engine = SpeechEngine()
ollama_client = OllamaClient()

def main():
    print("=" * 50)
    print("章节小说听书助手（边读边生成）")
    print(f"模型: {MODEL_NAME}")
    print(f"章节数: {len(CHAPTER_PROMPTS)}")
    print("提示: 先生成第1章并立即朗读，后台生成后续章节")
    print("=" * 50)
    
    if not CHAPTER_PROMPTS or len(CHAPTER_PROMPTS) == 0:
        print("配置中的章节提示词为空")
        return
    
    q = queue.Queue(maxsize=5)
    
    # 先生成第1章
    first_prompt = CHAPTER_PROMPTS[0]
    print(f"\n开始生成第1章...")
    first_text = ollama_client.generate_streaming(first_prompt)
    
    if not first_text or not first_text.strip():
        print("\n第1章生成失败或无内容")
        return
    
    os.makedirs(CHAPTER_OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(CHAPTER_OUTPUT_DIR, f"chapter_{1:02d}.txt"), "w", encoding="utf-8") as f:
        f.write(first_text)

    def reader():
        while True:
            item = q.get()
            if item is None:
                break
            speech_engine.speak(item)
    
    def producer():
        for idx, prompt in enumerate(CHAPTER_PROMPTS[1:], start=2):
            print(f"\n开始生成第{idx}章...")
            text = ollama_client.generate_streaming(prompt)
            if text and text.strip():
                q.put(text)
                os.makedirs(CHAPTER_OUTPUT_DIR, exist_ok=True)
                with open(os.path.join(CHAPTER_OUTPUT_DIR, f"chapter_{idx:02d}.txt"), "w", encoding="utf-8") as f:
                    f.write(text)
            else:
                q.put(f"第{idx}章生成失败或无内容，跳过。")
        q.put(None)
    
    print("\n" + "=" * 50)
    print("开始朗读（后台继续生成后续章节）...")
    print("=" * 50)
    
    t_reader = threading.Thread(target=reader, daemon=True)
    t_reader.start()
    
    q.put(first_text)
    
    t_producer = threading.Thread(target=producer, daemon=True)
    t_producer.start()
    
    t_reader.join()
    
    print("\n" + "=" * 50)
    print("全部章节朗读完成！")
    print("=" * 50)

if __name__ == "__main__":
    main()