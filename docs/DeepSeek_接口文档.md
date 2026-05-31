# DeepSeek API 开发文档

## 概述

本文档整理了 DeepSeek API 的接口规范，用于本项目的槽位提取和文本生成功能。

## 基础信息

**官方文档**：https://platform.deepseek.com/api-docs

**API Base URL**：`https://api.deepseek.com`

**认证方式**：Bearer Token (API Key)

**兼容性**：完全兼容 OpenAI API 格式

---

## 1. Chat Completions API

### 1.1 端点信息

```
POST https://api.deepseek.com/chat/completions
```

### 1.2 当前支持的模型（2026）

| 模型 ID | 状态 | 适用场景 | 说明 |
|---------|------|---------|------|
| `deepseek-v4-flash` | 当前推荐 | 快速对话、摘要、提取、路由 | 速度快，适合高并发 |
| `deepseek-v4-pro` | 当前推荐 | 高级推理、编码、长文本分析 | 质量高，适合复杂任务 |
| `deepseek-chat` | 遗留别名 | 向后兼容 | 将于 2026/07/24 弃用 |
| `deepseek-reasoner` | 遗留别名 | 向后兼容 | 将于 2026/07/24 弃用 |

**推荐使用**：`deepseek-v4-flash`（本项目使用）

### 1.3 请求格式

#### 基本请求

```bash
curl https://api.deepseek.com/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${DEEPSEEK_API_KEY}" \
  -d '{
    "model": "deepseek-v4-flash",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello!"}
    ],
    "stream": false
  }'
```

#### 思考模式（Thinking Mode）

```json
{
  "model": "deepseek-v4-pro",
  "messages": [...],
  "thinking": {"type": "enabled"},
  "reasoning_effort": "high",
  "stream": false
}
```

**thinking 参数：**
- `{"type": "disabled"}`：关闭思考模式（默认）
- `{"type": "enabled"}`：启用思考模式

**reasoning_effort 参数：**
- `"low"`：低强度推理
- `"medium"`：中等强度推理
- `"high"`：高强度推理
- `"max"`：最大强度推理

### 1.4 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model` | string | 是 | 模型 ID |
| `messages` | array | 是 | 对话消息数组 |
| `temperature` | float | 否 | 采样温度 (0-2)，默认 1.0 |
| `max_tokens` | integer | 否 | 最大生成 token 数 |
| `top_p` | float | 否 | 核采样参数 (0-1)，默认 1.0 |
| `stream` | boolean | 否 | 是否流式输出，默认 false |
| `response_format` | object | 否 | 输出格式约束（JSON 模式） |
| `thinking` | object | 否 | 思考模式配置 |
| `reasoning_effort` | string | 否 | 推理强度 |

### 1.5 Messages 消息格式

```json
{
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful assistant."
    },
    {
      "role": "user",
      "content": "What is AI?"
    },
    {
      "role": "assistant",
      "content": "AI stands for..."
    }
  ]
}
```

**支持的 role 类型：**
- `system`：系统提示，定义助手的行为
- `user`：用户消息
- `assistant`：助手回复
- `tool`：工具调用结果

### 1.6 响应格式

#### 非流式响应

```json
{
  "id": "chatcmpl-xxx",
  "object": "chat.completion",
  "created": 1234567890,
  "model": "deepseek-v4-flash",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Hello! How can I help you today?"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 20,
    "total_tokens": 30
  }
}
```

**finish_reason 说明：**
- `stop`：正常结束
- `length`：达到最大长度限制
- `content_filter`：内容被过滤

---

## 2. JSON Output 模式

### 2.1 功能说明

JSON Output 模式强制模型输出符合指定格式的 JSON 字符串，适用于：
- **槽位提取**（本项目使用）
- 结构化数据提取
- API 响应格式化

### 2.2 使用方法

#### 请求示例

```json
{
  "model": "deepseek-v4-flash",
  "messages": [
    {
      "role": "system",
      "content": "你是一个地址提取助手。从用户的描述中提取两个地址，以 JSON 格式输出。"
    },
    {
      "role": "user",
      "content": "我在天安门，朋友在故宫"
    }
  ],
  "response_format": {
    "type": "json_object"
  },
  "temperature": 0.7
}
```

#### 响应示例

```json
{
  "choices": [
    {
      "message": {
        "content": "{\"my_location\": \"天安门\", \"friend_location\": \"故宫\"}"
      }
    }
  ]
}
```

### 2.3 最佳实践

**System Prompt 设计：**
- 明确说明输出格式
- 提供 JSON Schema 示例
- 强调必填字段

**示例：**
```
你是一个地址提取助手。从用户的语音转文字内容中提取两个人的位置信息。

输出格式（JSON）：
{
  "my_location": "我的位置",
  "friend_location": "朋友的位置"
}

要求：
1. 如果只提到一个位置，friend_location 设为 null
2. 如果没有明确的位置信息，两个字段都设为 null
3. 位置尽量保留原始表述
```

---

## 3. 槽位提取专用配置

### 3.1 适用模型

- **推荐**：`deepseek-v4-flash`
  - 速度快（2-3秒）
  - 成本低
  - 适合槽位提取等简单任务

### 3.2 参数配置

```python
{
  "model": "deepseek-v4-flash",
  "temperature": 0.3,  # 低温度，减少随机性
  "max_tokens": 200,   # 槽位提取输出较短
  "response_format": {"type": "json_object"},
  "thinking": {"type": "disabled"}  # 不需要思考模式
}
```

### 3.3 Prompt 模板

```python
SYSTEM_PROMPT = """
你是一个地理位置提取专家。从用户的语音转文字内容中，提取出两个人各自的位置信息。

输出 JSON 格式：
{
  "my_location": "我的位置（具体地名）",
  "friend_location": "朋友的位置（具体地名）",
  "confidence": "high/medium/low",
  "note": "备注信息（可选）"
}

提取规则：
1. 识别"我"、"我在"、"我的位置"等关键词提取 my_location
2. 识别"朋友"、"他/她在"、"对方在"等关键词提取 friend_location
3. 保留完整的地名（如"北京市朝阳区天安门"）
4. 如果某个位置不明确，对应字段设为 null
5. confidence 表示提取的置信度
"""

USER_PROMPT_TEMPLATE = """
请从以下文本中提取位置信息：

{recognized_text}
"""
```

---

## 4. 错误处理

### 4.1 常见错误码

| HTTP 状态码 | 错误类型 | 说明 | 处理建议 |
|------------|---------|------|---------|
| 400 | Bad Request | 请求格式错误 | 检查 JSON 格式和必填参数 |
| 401 | Unauthorized | API Key 无效 | 检查 API Key 是否正确 |
| 429 | Too Many Requests | 请求频率过高 | 实现重试机制 |
| 500 | Internal Server Error | 服务器错误 | 稍后重试 |
| 503 | Service Unavailable | 服务不可用 | 稍后重试 |

### 4.2 重试策略

```python
import time
import requests

def call_deepseek_with_retry(url, headers, data, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise
            wait_time = 2 ** attempt  # 指数退避
            time.sleep(wait_time)
```

---

## 5. 性能优化

### 5.1 降低延迟

- 使用 `deepseek-v4-flash` 而非 `deepseek-v4-pro`
- 关闭 thinking 模式
- 设置合理的 `max_tokens`
- 使用流式输出（如需实时展示）

### 5.2 降低成本

- 精简 system prompt
- 使用 `temperature: 0` 减少不必要的随机性
- 设置 `max_tokens` 限制输出长度

### 5.3 提高准确性

- 提供清晰的输出示例
- 使用 JSON Output 模式
- 设置合适的 temperature（0.3-0.7）

---

## 6. 安全性

### 6.1 API Key 管理

- ❌ 不要在代码中硬编码 API Key
- ❌ 不要将 API Key 提交到版本控制
- ✅ 使用环境变量或配置文件
- ✅ 定期轮换 API Key

### 6.2 输入验证

- 限制输入文本长度
- 过滤敏感信息
- 验证输出格式

---

## 7. 示例代码（Python）

### 7.1 简单调用

```python
import requests
import os

def call_deepseek(text):
    url = "https://api.deepseek.com/chat/completions"
    headers = {
        "Authorization": f"Bearer {os.getenv('DEEPSEEK_API_KEY')}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "deepseek-v4-flash",
        "messages": [
            {"role": "user", "content": text}
        ]
    }
    
    response = requests.post(url, headers=headers, json=data)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
```

### 7.2 槽位提取

```python
import json

def extract_locations(text):
    url = "https://api.deepseek.com/chat/completions"
    headers = {
        "Authorization": f"Bearer {os.getenv('DEEPSEEK_API_KEY')}",
        "Content-Type": "application/json"
    }
    
    system_prompt = """
    从文本中提取两个位置，输出 JSON：
    {"my_location": "...", "friend_location": "..."}
    """
    
    data = {
        "model": "deepseek-v4-flash",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.3
    }
    
    response = requests.post(url, headers=headers, json=data, timeout=30)
    response.raise_for_status()
    
    content = response.json()["choices"][0]["message"]["content"]
    return json.loads(content)
```

---

## 8. 定价信息（参考）

| 模型 | 输入价格 | 输出价格 |
|------|---------|---------|
| deepseek-v4-flash | 低 | 低 |
| deepseek-v4-pro | 中 | 中 |

*具体价格请查看官方网站*

---

## 9. 相关链接

- [DeepSeek 官方文档](https://platform.deepseek.com/api-docs)
- [API Keys 管理](https://platform.deepseek.com/api_keys)
- [使用限制](https://platform.deepseek.com/usage)

---

**文档版本：** v1.0  
**更新时间：** 2026-05-17  
**维护者：** Meeting Point Project Team
