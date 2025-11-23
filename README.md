<div align="center">

# 📚 InkWeaverX

### 智能小说生成与听书助手

*让AI为你编织故事，用声音陪伴你的阅读时光*

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Ollama](https://img.shields.io/badge/Ollama-Required-purple.svg)](https://ollama.ai/)

[快速开始](#-快速开始) • [功能特性](#-核心功能) • [使用指南](#-使用指南) • [API文档](#-api-接口)

![项目截图](asset/img/img.png)

</div>

---

## ✨ 项目简介

**InkWeaverX** 是一个功能强大的开源智能小说生成与听书助手，完美融合了：

- 🤖 **本地大语言模型** - 基于 Ollama，保护隐私的同时生成高质量内容
- 🎤 **高品质语音合成** - Edge TTS 提供自然流畅的中文女声朗读
- 🎨 **现代化 Web 界面** - 简洁优雅的用户体验
- 📖 **完整书籍管理** - 从创作到聆听的一站式解决方案

---
---

## 📦 Ollama 模型使用

<details>
<summary><b>🔥 高度自定义不受监管模型</b></summary>

```bash
# 运行成人小说编剧家模型
ollama run jimscard/adult-film-screenwriter-nsfw:latest
```

### 自定义模型

你可以根据 `Modelfile` 自定义你的提示词然后创建模型：

```bash
ollama create newModel -f ModelFile
```

</details>

---

## 🚀 核心功能

<table>
<tr>
<td width="50%">

### 📝 智能小说生成

- ✅ 基于本地大语言模型（Ollama）动态生成
- ✅ 自定义主题、标题和章节数量
- ✅ AI 自动生成章节标题
- ✅ 一键批量生成所有章节
- ✅ 详细描述增强 AI 理解

</td>
<td width="50%">

### 🎧 高品质语音朗读

- ✅ Edge TTS 成熟御姐音（晓墨）
- ✅ 可选 Pyttsx3 作为备选引擎
- ✅ 章节自动连续播放
- ✅ 实时播放状态显示和控制
- ✅ 即时停止响应

</td>
</tr>
<tr>
<td width="50%">

### ⏱️ 倒计时听书模式

- ✅ 设置听书时长，自动停止
- ✅ 实时倒计时显示
- ✅ 适合睡前使用的助眠模式
- ✅ 智能章节跳转

</td>
<td width="50%">

### 📚 完整书籍管理

- ✅ 创建和管理多本小说
- ✅ 章节状态追踪（已生成/未生成）
- ✅ 听书历史记录和统计
- ✅ 自动记录上次听书位置
- ✅ 继续听书功能

</td>
</tr>
</table>

---

---

## 🚀 快速开始

### 📦 环境要求

| 项目 | 版本 | 说明 |
|------|------|------|
| Python | 3.8+ | 推荐 3.10+ |
| Ollama | Latest | AI 内容生成 |
| 操作系统 | macOS/Linux | Windows 需额外配置 |

### 💻 安装步骤

#### 1️⃣ 克隆项目

```bash
git clone https://github.com/ArtLjn/InkWeaverX.git
cd InkWeaverX
```

#### 2️⃣ 安装依赖

```bash
pip3 install -r requirements.txt
```

#### 3️⃣ 配置 Ollama

```bash
# 启动 Ollama 服务
ollama serve

# 在另一个终端下载模型
ollama pull llama2  # 或使用其他模型
```

#### 4️⃣ 启动服务

<details>
<summary>🔹 <b>方式一：使用启动脚本（推荐）</b></summary>

```bash
chmod +x start.sh
./start.sh
```

</details>

<details>
<summary>🔹 <b>方式二：直接运行</b></summary>

```bash
python3 api_server.py
```

</details>

#### 5️⃣ 访问应用

🎉 打开浏览器访问: **[http://localhost:8000](http://localhost:8000)**

---

---

## 📸 功能展示

<div align="center">

### 🌈 界面预览

<table>
<tr>
<td align="center">
<img src="asset/img/img_1.png" width="400"/>
<br/>
<b>📚 主界面预览</b>
</td>
<td align="center">
<img src="asset/img/img_2.png" width="400"/>
<br/>
<b>⏰ 倒计时听书功能</b>
</td>
</tr>
</table>

### 📚 书籍管理界面

<img src="asset/img/img_3.png" width="800"/>

</div>

---

---

## 📂 项目结构

```
InkWeaverX/
├── 📦 api_server.py          # FastAPI 后端服务
├── 📝 main.py                # 命令行版本
├── ⚙️ config.py              # 配置文件
├── 🎤 speech_engine.py       # 语音引擎
├── 🤖 ollama_client.py       # Ollama API 客户端
├── 📚 book_manager.py        # 书籍管理器
├── 🌐 static/                # 前端静态文件
│   ├── index.html         # Web 界面
│   ├── index.js           # 前端交互逻辑
│   └── index.css          # 样式表
├── 🖼️ asset/                 # 资源文件和截图
├── 📖 books/                 # 书籍存储目录
├── 💾 requirements.txt       # Python 依赖
└── 🚀 start.sh               # 启动脚本
```

---

---

## ⚙️ 配置说明

编辑 `config.py` 文件进行个性化配置：

<details>
<summary><b>🤖 Ollama 配置</b></summary>

```python
# Ollama API 配置
OLLAMA_API_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "你的模型名称"  # 如: llama2, mistral
```

</details>

<details>
<summary><b>🌐 服务器配置</b></summary>

```python
SERVER_HOST = "0.0.0.0"  # 监听所有网卡
SERVER_PORT = 8000        # 默认端口
```

</details>

<details>
<summary><b>🎤 语音配置</b></summary>

```python
# 语音引擎选择
VOICE_PROVIDER = "edge"  # 'edge' 或 'pyttsx3'

# Edge-TTS 配置（默认使用晓墨 - 成熟御姐音）
EDGE_VOICE = "zh-CN-XiaomoNeural"
EDGE_RATE = "+0%"   # 语速: -50% 到 +100%
EDGE_PITCH = "+0Hz" # 音调调节
```

**可用声音选项：**
- `zh-CN-XiaomoNeural` - 晓墨（成熟御姐）⭐
- `zh-CN-XiaoxiaoNeural` - 晓晓（温柔甜美）
- `zh-CN-XiaohanNeural` - 晓涵（清新甜美）
- `zh-CN-XiaomengNeural` - 晓梦（可爱萝莉）

</details>

<details>
<summary><b>📝 章节生成配置</b></summary>

```python
# 默认章节字数
DEFAULT_CHAPTER_LENGTH = 1500

# 章节提示词模板
CHAPTER_PROMPT_TEMPLATE = """请写一个{theme}的第{index}章..."""
```

</details>

---

---

## 🎯 使用指南

### 💻 Web 界面操作

<table>
<tr>
<td width="50%">

#### 📝 1. 创建书籍

1. 点击 **"创建新书"** 按钮
2. 填写书籍名称、主题
3. 设置章节数量
4. 添加详细描述（可选）
5. 确认创建

</td>
<td width="50%">

#### ⚙️ 2. 生成章节

- **单章生成**: 点击章节后的 "生成" 按钮
- **批量生成**: 点击顶部 "批量生成所有章节"
- 等待 AI 生成内容

</td>
</tr>
<tr>
<td width="50%">

#### 🎧 3. 听书操作

- **播放章节**: 点击 "播放" 按钮
- **停止播放**: 点击右侧 "停止播放"
- **倒计时模式**: 设置时长后自动播放
- **继续听书**: 点击 "继续上次位置"

</td>
<td width="50%">

#### 📖 4. 其他功能

- **预览内容**: 点击 "预览" 查看文本
- **听书历史**: 查看听书记录和统计
- **切换书籍**: 在书籍列表中选择
- **删除书籍**: 点击书籍后的删除按钮

</td>
</tr>
</table>

---

---

### 📡 API 接口

<details>
<summary><b>📚 书籍管理 API</b></summary>

```http
# 获取书籍列表
GET /api/books

# 创建新书
POST /api/books
Body: {"name": "书名", "theme": "主题", "chapter_count": 10}

# 删除书籍
DELETE /api/books/{book_name}
```

</details>

<details>
<summary><b>📝 章节管理 API</b></summary>

```http
# 生成章节
POST /api/books/{book_name}/chapters/{index}/generate

# 获取章节内容
GET /api/books/{book_name}/chapters/{index}

# 批量生成章节
POST /api/books/{book_name}/chapters/generate-all
```

</details>

<details>
<summary><b>🎧 播放控制 API</b></summary>

```http
# 播放章节
POST /api/books/{book_name}/chapters/{index}/read

# 停止播放
POST /api/playback/stop

# 获取播放状态
GET /api/status/playback

# 倒计时听书
POST /api/playback/countdown
Body: {"book_name": "书名", "duration_minutes": 30}
```

</details>

<details>
<summary><b>📊 历史记录 API</b></summary>

```http
# 获取听书历史
GET /api/history/listening?limit=20

# 获取书籍统计
GET /api/history/book/{book_name}/statistics

# 获取最后位置
GET /api/history/book/{book_name}/last-position

# 清空历史
DELETE /api/history/clear
```

</details>

---

---

## 💡 提示与技巧

<table>
<tr>
<td width="50%">

### 🎯 使用建议

- 🤖 **模型选择**: 尝试不同 Ollama 模型，产生不同风格内容
- 🎤 **语音调节**: 调整语速和音调获得最佳体验
- ⏱️ **批量生成**: 长小说建议使用批量功能
- 💾 **缓存机制**: 语音自动缓存，重复听更快

</td>
<td width="50%">

### 🚀 性能优化

- ⚡ **章节长度**: 调整 `DEFAULT_CHAPTER_LENGTH` 平衡质量和速度
- 📊 **并发控制**: 批量生成时注意系统资源
- 🎯 **提示词优化**: 精确的描述提升生成质量
- 🛠️ **定期清理**: 清理不需要的书籍和历史

</td>
</tr>
</table>

---

---

## 🔧 高级配置

<details>
<summary><b>🎤 修改语音引擎</b></summary>

**使用 Edge-TTS（推荐）**

```python
VOICE_PROVIDER = "edge"
EDGE_VOICE = "zh-CN-XiaomoNeural"  # 晓墨 - 成熟御姐音

# 其他可用声音:
# zh-CN-XiaoxiaoNeural  # 晓晓 - 温柔甜美
# zh-CN-XiaohanNeural   # 晓涵 - 清新甜美
# zh-CN-XiaomengNeural  # 晓梦 - 可爱萝莉
# zh-CN-YunjianNeural   # 云健 - 磁性男声
```

**使用系统语音**

```python
VOICE_PROVIDER = "pyttsx3"
```

</details>

<details>
<summary><b>🌐 自定义服务器端口</b></summary>

```python
SERVER_PORT = 8080  # 修改为你需要的端口
SERVER_HOST = "127.0.0.1"  # 仅本地访问
# 或
SERVER_HOST = "0.0.0.0"  # 允许外部访问
```

</details>

<details>
<summary><b>🤖 切换 Ollama 模型</b></summary>

```python
# 更换为其他模型
MODEL_NAME = "mistral"      # Mistral 模型
MODEL_NAME = "llama2"       # Llama 2 模型
MODEL_NAME = "codellama"    # Code Llama 模型

# 自定义模型
MODEL_NAME = "your-custom-model"  # 你自己创建的模型
```

</details>

---

---

## ⚠️ 注意事项

> ❗ **重要提示**

<table>
<tr>
<td width="50%">

### 🔴 必要条件

1. 🤖 **Ollama 服务**: 使用前必须启动 `ollama serve`
2. 🌐 **网络连接**: Edge-TTS 需要网络才能工作
3. 📊 **系统资源**: AI 生成过程会占用一定资源
4. 👤 **内容审核**: 请确保生成内容符合法规

</td>
<td width="50%">

### 🟡 建议配置

1. 💻 **操作系统**: macOS/Linux 体验最佳
2. 🐍 **Python 版本**: 推荐 3.10+ 版本
3. 💾 **磁盘空间**: 保留足够存储书籍和音频
4. 🔒 **隐私保护**: 本地运行，数据不外泄

</td>
</tr>
</table>

---

## 🐛 常见问题

**Q: 无法播放语音？**
A: 确保已安装 Edge-TTS 并且有网络连接，或切换到 pyttsx3 引擎

**Q: Ollama 连接失败？**
A: 检查 Ollama 服务是否运行：`ollama serve`

**Q: 生成速度慢？**
A: 这取决于你的模型大小和硬件性能，可以考虑使用更小的模型

**Q: 端口被占用？**
A: 修改 config.py 中的 SERVER_PORT 配置

## 📄 许可证

本项目仅供学习交流使用。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**享受你的听书之旅！** 📚✨
