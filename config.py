# 配置文件
OLLAMA_API_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "lo_sao_huo:latest"

# 服务器配置
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 8000

# 语音配置
SPEECH_RATE = 180      # 语速
SPEECH_VOLUME = 0.9    # 音量

# 朗读工具配置
VOICE_PROVIDER = "edge"  # 可选: 'edge' 或 'pyttsx3'
EDGE_VOICE = "zh-CN-XiaoyuNeural"  # 使用小语，成熟御姐音
EDGE_RATE = "+0%"   # 语速调节: 例如 '-5%' 更慢，'+5%' 更快
EDGE_PITCH = "+0Hz" # 音调调节: 例如 '-2Hz' 更低沉，'+2Hz' 更明亮


# 系统提示词 - 强制使用中文
SYSTEM_PROMPT = "你必须使用中文回复所有问题。请注意，无论用户使用什么语言提问，你都必须用中文回答。"

# 智能听书配置
AVERAGE_READING_SPEED = 300  # 平均朗读速度（字/分钟）
DEFAULT_CHAPTER_LENGTH = 1500  # 默认章节字数
DEFAULT_LISTENING_DURATION = 30  # 默认听书时长（分钟）

# 书籍存储目录
BOOKS_BASE_DIR = "books"  # 所有书籍的根目录

CHAPTER_OUTPUT_DIR = "chapters"

# 默认章节提示词模板（用于动态生成）
DEFAULT_BOOK_THEME = "都市爱情小说"
CHAPTER_PROMPT_TEMPLATE = """请写一个{theme}的第{index}章，章节标题：{title}。

{description_part}

要求：
1) 字数控制在{length}字左右
2) 情节连贯有趣
3) 使用中文写作
4) 符合书籍的整体设定和风格
"""

# AI章节标题生成提示词
CHAPTER_TITLES_PROMPT = """
你是一个专业的小说章节创建助手。

请根据以下信息为小说生成章节标题：
- 书名：{book_name}
- 主题：{theme}
- 章节数量：{chapter_count}
{description_part}

要求：
1. 生成{chapter_count}个章节标题
2. 每个标题格式：“第X章：标题内容”
3. 标题要有连贯性，符合小说发展逻辑
4. 标题要吸引人，能体现该章节的主要内容
5. 使用中文
6. 每行一个标题，不要编号

请直接输出章节标题列表，每行一个：
"""

# 兼容旧版本：默认章节提示词
# 小说章节配置（可在此自定义10个章节的提示词）
CHAPTER_PROMPTS = [
    "小说第1章：开端。写一个长篇中文小说的第一章，铺垫世界观与主线人物，语气流畅且吸引人。",
    "小说第2章：冲突。承接上一章，推动主要矛盾升级，保持人物动机一致与情节连贯。",
    "小说第3章：转折。引入关键转折或新的线索，注意与前文逻辑相符。",
    "小说第4章：成长。刻画主角在冲突中的成长与抉择。",
    "小说第5章：扩展。拓展世界观或配角线，保持主线推进不丢失。",
    "小说第6章：危机。让主要冲突达到一个高点，制造紧张与悬念。",
    "小说第7章：合流。把前面分散的线索逐步汇合，预示最终走向。",
    "小说第8章：对决。安排一场关键冲突的正面交锋，保持节奏紧凑。",
    "小说第9章：代价。展示冲突的后果与人物的代价，深化主题。",
    "小说第10章：收束。给出具有余韵的结局或开放式尾声，呼应全书主题。"
]
