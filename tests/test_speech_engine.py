import unittest
from unittest.mock import patch
import speech_engine


class TestSpeechEngineEdge(unittest.TestCase):
    def test_speak_edge_calls_edge_method(self):
        # 将语音提供者切换为 edge，确保 speak 走 edge 分支
        with patch.object(speech_engine, 'VOICE_PROVIDER', 'edge'):
            engine = speech_engine.SpeechEngine()
            with patch.object(speech_engine.SpeechEngine, '_speak_edge') as mock_edge:
                engine.speak("测试文本")
                mock_edge.assert_called_once()


class TestEdgePlayback(unittest.TestCase):
    def test_edge_invokes_afplay(self):
        # 在 edge 模式下，合成完成后应调用系统播放器 afplay
        with patch.object(speech_engine, 'VOICE_PROVIDER', 'edge'):
            class DummyComm:
                def __init__(self, text, voice, rate=None, pitch=None):
                    pass
                async def save(self, path):
                    with open(path, 'wb') as f:
                        f.write(b'')
            with patch.object(speech_engine, 'edge_tts') as mock_edge_tts, \
                 patch('speech_engine.subprocess.run') as mock_run:
                mock_edge_tts.Communicate = DummyComm
                engine = speech_engine.SpeechEngine()
                engine.speak("测试文本")
                mock_run.assert_called()
                args, kwargs = mock_run.call_args
                assert 'afplay' in args[0]

class TestPyttsx3Playback(unittest.TestCase):
    def test_pyttsx3_calls_say_and_run(self):
        # 在 pyttsx3 模式下，应该调用 say 和 runAndWait
        with patch.object(speech_engine, 'VOICE_PROVIDER', 'pyttsx3'):
            class DummyEngine:
                def setProperty(self, name, value):
                    pass
                def getProperty(self, name):
                    if name == 'voices':
                        return []
                    return None
                def say(self, text):
                    pass
                def runAndWait(self):
                    pass
            dummy = DummyEngine()
            with patch.object(speech_engine.pyttsx3, 'init', return_value=dummy):
                engine = speech_engine.SpeechEngine()
                with patch.object(dummy, 'say') as mock_say, \
                     patch.object(dummy, 'runAndWait') as mock_run:
                    engine.speak("测试文本")
                    mock_say.assert_called_once()
                    mock_run.assert_called_once()

if __name__ == '__main__':
    unittest.main()
