# 相遇点推荐助手

🗺️ 一个基于语音交互的智能相遇点推荐应用，用户通过语音描述自己和朋友的位置，系统自动推荐合适的相遇地点并语音播报。

## 项目概述

### 应用场景

两个朋友想要见面，但不知道在哪里相遇更合适。用户打开网页应用，用语音说出："我在天安门，朋友在故宫"，系统会自动：
1. 识别语音内容
2. 提取两人位置
3. 计算推荐的相遇点
4. 用语音播报结果

### 技术架构

```
┌─────────────┐
│   前端      │  React + Vite (5177端口)
│  录音上传   │  
└──────┬──────┘
       │ HTTP
       ↓
┌─────────────┐
│   后端      │  FastAPI (8013端口)
│  处理链路   │  
└──────┬──────┘
       │
       ├─→ 阿里云百炼 ASR（语音→文本）
       ├─→ DeepSeek（提取位置槽位）
       ├─→ 高德地图 MCP（计算相遇点）
       ├─→ DeepSeek（生成回答）
       └─→ 阿里云百炼 TTS（文本→语音）
```

## 项目结构

```
meeting/
├── frontend/              # 前端应用
│   ├── src/
│   │   ├── App.jsx       # 主组件（录音、上传、播放）
│   │   ├── App.css       # 样式
│   │   └── main.jsx      # 入口文件
│   ├── package.json
│   └── README.md
│
├── backend/               # 后端服务
│   ├── services/         # 服务模块
│   │   ├── asr_service.py    # ASR 语音识别 ✅
│   │   ├── deepseek_service.py  # DeepSeek 槽位提取和生成 ✅
│   │   ├── amap_service.py   # 高德地图服务 ✅
│   │   └── tts_service.py    # TTS 语音合成 ✅
│   ├── Storage/          # 音频和结果存储
│   ├── main.py           # 主应用
│   ├── requirements.txt
│   ├── .env.example      # 配置模板
│   └── README.md
│
├── docs/                  # 文档
│   └── 百炼_接口文档.md  # 百炼平台 API 文档
│
├── .cursor/              # Cursor 配置
│   └── skills/           # 自定义技能
│
└── .env                  # 环境配置（需自行创建）
```

## 快速开始

### 环境要求

- **Node.js** 18+（前端）
- **Python** 3.11+（后端）
- **阿里云百炼 API Key**
- **DeepSeek API Key**
- **高德地图 API Key**

### 1. 克隆项目

```bash
git clone <repository-url>
cd meeting
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填写必要的 API Key：

```ini
# 阿里云百炼 API Key
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxx

# DeepSeek API Key
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxx

# 高德地图 API Key
AMAP_MAPS_API_KEY=your_amap_api_key_here
```

### 3. 启动后端服务

```bash
cd backend
pip install -r requirements.txt
python main.py
```

后端将运行在 `http://localhost:8013`

### 4. 启动前端应用

打开新的终端：

```bash
cd frontend
npm install
npm run dev
```

前端将运行在 `http://localhost:5177`

### 5. 访问应用

打开浏览器访问 `http://localhost:5177`，点击麦克风按钮开始使用！

## 完整处理链路

### 当前已实现

1. ✅ **前端录音**：用户点击麦克风录制语音
2. ✅ **音频上传**：前端将音频文件上传到后端
3. ✅ **ASR 识别**：后端调用百炼 ASR 将语音转为文本
4. ✅ **槽位提取**：DeepSeek 从文本中提取两人位置
5. ✅ **地图服务**：高德 MCP 计算推荐相遇点
6. ✅ **生成回答**：DeepSeek 生成自然语言回答
7. ✅ **TTS 合成**：百炼 TTS 将文本转为语音
8. ✅ **前端播放**：自动播放语音回答

## 技术选型

### 前端
- **React 18**：UI 框架
- **Vite 5**：构建工具
- **Axios**：HTTP 客户端
- **Web Audio API**：录音功能

### 后端
- **FastAPI**：现代 Python Web 框架
- **Uvicorn**：ASGI 服务器
- **Requests**：HTTP 请求库
- **python-dotenv**：环境变量管理

### 外部服务
- **阿里云百炼**：ASR 和 TTS
- **DeepSeek**：NLP 槽位提取和文本生成
- **高德地图 MCP**：地理位置服务

## API 文档

### 后端接口

#### 健康检查
```http
GET http://localhost:8013/
```

#### 音频处理
```http
POST http://localhost:8013/api/process-audio
Content-Type: multipart/form-data

audio: <audio file>
```

#### 音频列表
```http
GET http://localhost:8013/api/audio-list
```

详细文档见：
- [后端 API 文档](backend/README.md)
- [百炼平台接口文档](docs/百炼_接口文档.md)

## 开发进度

### Phase 1: 基础框架 ✅
- [x] 前端 React 应用
- [x] 录音和上传功能
- [x] 后端 FastAPI 服务
- [x] 音频接收和存储

### Phase 2: ASR 集成 ✅
- [x] 百炼 ASR API 文档整理
- [x] ASR 服务模块开发
- [x] ASR 结果保存
- [x] 清除代理环境变量

### Phase 3: 槽位提取 ✅
- [x] DeepSeek API 文档整理
- [x] DeepSeek 服务模块开发
- [x] 槽位提取逻辑
- [x] 位置信息结构化

### Phase 4: 地图服务 ✅
- [x] 高德 MCP 服务接入
- [x] MCP 客户端封装
- [x] 相遇点计算逻辑
- [x] MCP 调用日志存储

### Phase 5: 回答生成 ✅
- [x] DeepSeek 文本生成
- [x] 自然语言模板
- [x] 回答优化

### Phase 6: TTS 合成 ✅
- [x] 百炼 TTS API 集成
- [x] TTS 服务模块开发
- [x] 音频文件下载和存储
- [x] 前端播放优化

### Phase 7: 优化和测试 ⏳
- [ ] 错误处理完善
- [ ] 性能优化
- [ ] 用户体验优化
- [ ] 单元测试
- [ ] 集成测试

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `PORT` | 后端端口 | 8013 |
| `STORAGE_PATH` | 存储路径 | ./Storage |
| `DASHSCOPE_API_KEY` | 百炼 API Key | - |
| `DASHSCOPE_ASR_ENDPOINT` | ASR 端点 | https://dashscope.aliyuncs.com/... |
| `DASHSCOPE_TTS_ENDPOINT` | TTS 端点 | https://dashscope.aliyuncs.com/... |
| `ASR_MODEL` | ASR 模型 | qwen3-asr-flash |
| `TTS_MODEL` | TTS 模型 | qwen3-tts-flash |
| `TTS_VOICE` | TTS 音色 | Cherry |

### 获取 API Key

- **阿里云百炼**：https://help.aliyun.com/zh/model-studio/get-api-key
- **DeepSeek**：https://platform.deepseek.com/

## 故障排查

### 前端无法连接后端

**检查项：**
1. 后端服务是否启动（`http://localhost:8013`）
2. 端口是否被占用
3. 防火墙设置

### ASR 识别失败

**检查项：**
1. `.env` 文件中 `DASHSCOPE_API_KEY` 是否正确
2. API Key 是否有效（未过期、额度充足）
3. 网络连接是否正常
4. 代理设置（代码会自动清除）

### 录音无法工作

**检查项：**
1. 浏览器麦克风权限
2. HTTPS 环境（本地开发 localhost 可用）
3. 浏览器兼容性（推荐 Chrome/Edge）

## 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

MIT License

## 联系方式

如有问题或建议，请提交 Issue。

---

**开发团队：** Meeting Point Project Team  
**更新时间：** 2026-05-17  
**版本：** v1.0.0-beta
