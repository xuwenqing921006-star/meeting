# 问题修复：MCP Session 生命周期管理

## 🐛 问题描述

**错误信息：**
```json
{
  "detail": "地图服务调用失败: 地理编码失败"
}
```

**MCP 日志显示的实际错误：**
```json
{
  "success": false,
  "error": "'NoneType' object has no attribute 'call_tool'"
}
```

## 🔍 根本原因

### 问题分析

原来的代码在 `AmapMCPService.initialize()` 中使用了 `async with` 上下文管理器：

```python
async def initialize(self):
    async with streamable_http_client(self.mcp_url) as streams:
        async with ClientSession(read_stream, write_stream) as session:
            self.session = session  # ❌ 问题在这里
            await session.initialize()
            # ... 其他操作
```

**问题：**
1. `async with` 上下文管理器在退出时会自动关闭 session
2. `self.session` 保存的引用在上下文退出后就失效了
3. 后续调用 `self.session.call_tool()` 时，session 已经是 None 或已关闭

### 为什么会这样？

- `async with` 是 Python 的异步上下文管理器
- 它会自动调用 `__aenter__()` 进入和 `__aexit__()` 退出
- 退出时会清理资源，关闭连接
- 因此 session 的生命周期仅限于 `initialize()` 函数内部

## ✅ 解决方案

### 1. 重新设计 Session 管理

保存上下文管理器的引用，而不是 session 对象：

```python
class AmapMCPService:
    def __init__(self, config, storage_path):
        # ...
        self._session_context = None  # 保存 session 上下文
        self._streams_context = None  # 保存 streams 上下文
    
    async def initialize(self):
        # 建立持久连接
        self._streams_context = streamable_http_client(self.mcp_url)
        streams = await self._streams_context.__aenter__()
        read_stream, write_stream, *_ = streams
        
        self._session_context = ClientSession(read_stream, write_stream)
        session = await self._session_context.__aenter__()
        
        # 初始化
        await session.initialize()
        # ...
```

### 2. 添加清理方法

```python
async def close(self):
    """关闭 MCP 连接"""
    try:
        if self._session_context:
            await self._session_context.__aexit__(None, None, None)
        if self._streams_context:
            await self._streams_context.__aexit__(None, None, None)
        logger.info("🔌 MCP 连接已关闭")
    except Exception as e:
        logger.error(f"❌ 关闭 MCP 连接失败: {str(e)}")
```

### 3. 修改 call_tool 方法

```python
async def call_tool(self, tool_name: str, arguments: Dict) -> Dict:
    # 检查 session 是否已初始化
    if not self._session_context:
        raise RuntimeError("MCP session 未初始化，请先调用 initialize()")
    
    # 获取当前 session
    session = self._session_context._session
    
    # 调用工具
    result = await session.call_tool(tool_name, arguments=arguments)
    # ...
```

### 4. 在应用关闭时清理资源

在 `main.py` 中添加 shutdown 事件：

```python
@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时清理资源"""
    if amap_service and amap_service._initialized:
        await amap_service.async_service.close()
        logger.info("✅ MCP 连接已关闭")
```

## 🔧 修复的文件

1. **`backend/services/amap_service.py`**
   - 重新设计 `AmapMCPService` 类的 session 管理
   - 添加 `_session_context` 和 `_streams_context` 成员变量
   - 实现 `close()` 方法
   - 修改 `call_tool()` 方法获取 session 的方式

2. **`backend/main.py`**
   - 添加 `@app.on_event("shutdown")` 处理器
   - 在关闭时调用 `amap_service.async_service.close()`

## 📚 Python 异步上下文管理器知识

### 什么是上下文管理器？

```python
# 同步上下文管理器
with open('file.txt') as f:
    content = f.read()
# 文件在这里自动关闭

# 异步上下文管理器
async with aiohttp.ClientSession() as session:
    response = await session.get(url)
# session 在这里自动关闭
```

### 生命周期

```python
async with ContextManager() as obj:
    # 1. 调用 __aenter__()，创建资源
    # 2. obj 在这个作用域内有效
    pass
# 3. 调用 __aexit__()，清理资源
# 4. obj 在这里失效
```

### 如何保持生命周期？

```python
# ❌ 错误：引用会失效
async def initialize(self):
    async with ContextManager() as obj:
        self.obj = obj  # obj 在退出时失效

# ✅ 正确：保存上下文管理器
async def initialize(self):
    self._context = ContextManager()
    obj = await self._context.__aenter__()
    # obj 的生命周期由 self._context 控制

async def close(self):
    await self._context.__aexit__(None, None, None)
```

## 🎯 测试验证

### 1. 重启服务

```bash
python main.py
```

### 2. 查看启动日志

应该看到：
```
============================================================
🚀 正在启动会议点推荐助手后端服务...
============================================================
✅ [1/3] ASR 服务初始化成功
✅ [2/3] DeepSeek 服务初始化成功
🔗 正在连接高德 MCP 服务...
✅ MCP 连接初始化成功
📋 可用工具列表 (12 个):
   - maps_geo
   - maps_regeocode
   - maps_distance
   ...
✅ [3/3] 高德 MCP 地图服务初始化成功
============================================================
🎉 服务启动完成！
============================================================
```

### 3. 测试请求

录制语音："我在杭州东站，朋友在西湖"

### 4. 查看 MCP 日志

检查 `Storage/mcp_request_*.json` 和 `mcp_response_*.json`：

**请求日志：**
```json
{
  "timestamp": "20260517_151234_567890",
  "tool_name": "maps_geo",
  "arguments": {
    "address": "杭州东站"
  }
}
```

**响应日志（成功）：**
```json
{
  "timestamp": "20260517_151234_567890",
  "tool_name": "maps_geo",
  "success": true,
  "result": {
    "geocodes": [
      {
        "formatted_address": "浙江省杭州市江干区...",
        "location": "120.212,30.289"
      }
    ]
  }
}
```

## ⚠️ 注意事项

1. **确保 API Key 有效**
   - 检查 `.env` 中的 `AMAP_MAPS_API_KEY`
   - 确认 Key 有地理编码权限
   - 检查 Key 是否有额度限制

2. **网络连接**
   - 确保可以访问 `https://mcp.amap.com/`
   - 检查防火墙设置
   - 确认没有代理干扰

3. **依赖版本**
   - 确保安装了 `mcp>=1.14.0`
   - 检查是否有版本冲突

## 📖 相关资源

- [Python Async Context Managers](https://docs.python.org/3/reference/datamodel.html#async-context-managers)
- [高德地图 MCP 服务文档](https://lbs.amap.com/api/mcp-server)
- [MCP 协议规范](https://modelcontextprotocol.io/)

---

**修复完成时间：** 2026-05-17 15:15  
**版本：** v3.0 - 修复 Session 生命周期管理
