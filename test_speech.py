#!/usr/bin/env python3
# 测试语音引擎功能

from speech_engine import SpeechEngine
import time

def test_speech_engine():
    print("开始测试语音引擎...")
    
    # 创建语音引擎实例
    engine = SpeechEngine()
    
    try:
        # 测试简单文本朗读
        test_text = "这是一个语音合成测试。测试语音引擎是否正常工作。"
        print(f"要朗读的文本: {test_text}")
        
        print("开始朗读...")
        engine.speak(test_text)
        print("朗读完成")
        
        # 给一些时间让播放完成
        time.sleep(5)
        
        print("测试成功！")
    except Exception as e:
        print(f"测试失败: {e}")
    finally:
        print("测试结束")

if __name__ == "__main__":
    test_speech_engine()
