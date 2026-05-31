# 相遇点推荐助手 - 后端服务

基于 FastAPI 的后端服务，实现语音交互式相遇点推荐功能。

## 功能特性

- 🎤 **ASR 语音识别**：使用阿里云百炼 Qwen-ASR Flash 模型 ✅
- 🤖 **槽位提取**：使用 DeepSeek 提取位置信息 ✅
- 🗺️ **地图服务**：调用高德 MCP 服务计算相遇点 ✅
- 💬 **智能回答**：使用 DeepSeek 生成自然语言回答 ✅
- 🔊 **TTS 语音合成**：使用阿里云百炼 Qwen-TTS Flash 模型 ✅

## 技术栈

- **Python 3.11+**
- **FastAPI**：现代化的 Web 框架
- **Uvicorn**：ASGI 服务器
- **Requests**：HTTP 请求库
- **python-dotenv**：环境变量管理

## 项目结构

```
backend/
├── main.py              # 主应用入口
├── services/            # 服务模块
│   ├── __init__.py
│   ├── asr_service.py   # ASR 语音识别服务 ✅
│   ├── deepseek_service.py  # DeepSeek 服务 ✅
│   ├── amap_service.py  # 高德地图服务 ✅
│   └── tts_service.py   # TTS 语音合成服务 ✅
├── Storage/             # 音频和结果存储目录
├── requirements.txt     # 依赖列表
├── .env                 # 环境配置（需自行创建）
└── .env.example         # 环境配置模板
```

## 安装步骤

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，并填写配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填写必要的 API Key：

```ini
# 阿里云百炼 API Key（必填）
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxx

# 其他配置保持默认即可
```

**获取 API Key：**
- 阿里云百炼：https://help.aliyun.com/zh/model-studio/get-api-key

### 3. 启动服务

```bash
python main.py
```

服务将运行在 `http://localhost:8013`

## API 接口

### 1. 健康检查

```http
GET /
```

**响应示例：**
```json
{
  "status": "ok",
  "message": "会议点推荐助手后端服务运行中",
  "version": "1.0.0",
  "services": {
    "asr": "enabled"
  }
}
```

### 2. 音频处理（主接口）

```http
POST /api/process-audio
Content-Type: multipart/form-data

audio: <audio file>
```

**处理流程：**
1. 接收并保存音频文件
2. ASR 语音识别 → 文本
3. DeepSeek 槽位提取 → 位置信息
4. 高德 MCP 服务 → 相遇点推荐
5. DeepSeek 生成回答 → 自然语言
6. TTS 语音合成 → 音频文件

**响应：**
- 返回 TTS 合成后的音频文件（WAV 格式）
- HTTP Header 包含处理信息：
  - `X-Request-ID`: 请求 ID
  - `X-ASR-Text`: 识别的文本
  - `X-My-Location`: 我的位置
  - `X-Friend-Location`: 朋友的位置
  - `X-Meeting-Point`: 推荐相遇点
  - `X-Answer-Text`: 回答文本
  - `X-Result-File`: 结果文件名

### 3. 音频文件列表

```http
GET /api/audio-list
```

**响应示例：**
```json
{
  "count": 5,
  "files": [
    {
      "filename": "audio_20260517_134547_032025.webm",
      "size": 45678,
      "created_at": "2026-05-17T13:45:47"
    }
  ]
}
```

## 开发进度

- [x] 基础框架搭建
- [x] 音频接收和存储
- [x] ASR 语音识别集成
- [x] ASR 结果保存
- [x] DeepSeek 槽位提取
- [x] 高德 MCP 服务调用
- [x] DeepSeek 回答生成
- [x] TTS 语音合成
- [ ] 错误处理优化
- [ ] 性能优化

## 存储说明

`Storage/` 目录下保存以下文件：

- `audio_*.webm`：上传的原始音频文件
- `asr_*.json`：ASR 识别结果（JSON 格式）
- `slot_*.json`：槽位提取结果（JSON 格式）
- `mcp_request_*.json`：MCP 请求日志
- `mcp_response_*.json`：MCP 响应日志
- `result_*.json`：最终处理结果（包含所有步骤）
- `tts_*.wav`：TTS 合成的音频
- `tts_*_info.json`：TTS 合成信息

## 故障排查

### ASR 服务初始化失败

**症状：**
```
❌ ASR 服务初始化失败: DASHSCOPE_API_KEY 未配置
```

**解决方案：**
1. 检查 `.env` 文件是否存在
2. 检查 `DASHSCOPE_API_KEY` 是否填写
3. 确保 API Key 有效

### 网络请求失败

**症状：**
```
❌ ASR 网络请求失败: ...
```

**解决方案：**
1. 检查网络连接
2. 确认代理环境变量已清除（代码会自动处理）
3. 检查防火墙设置

### 音频文件过大

**症状：**
```
音频文件过大: xxx bytes，最大支持 10485760 bytes
```

**解决方案：**
- ASR 限制音频文件不超过 10MB
- 限制录音时长不超过 5 分钟

## 开发指南

### 添加新服务

1. 在 `services/` 目录下创建服务模块
2. 在 `services/__init__.py` 中导出
3. 在 `main.py` 的 `startup_event` 中初始化
4. 在 `process_audio` 接口中调用

### 日志查看

日志格式：
```
2026-05-17 13:45:47 - __main__ - INFO - 📥 正在保存音频文件...
```

包含以下信息：
- 时间戳
- 模块名称
- 日志级别
- 日志内容（带 emoji 标识）

## 相关文档

- [百炼平台接口文档](../docs/百炼_接口文档.md)
- [前端 README](../frontend/README.md)

## 许可证

MIT License
