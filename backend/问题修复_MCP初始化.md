# 问题修复：MCP 服务初始化和调用错误

## 🐛 问题描述

### 问题 1：初始化警告
**错误信息：**
```
RuntimeWarning: coroutine 'AmapMCPService.initialize' was never awaited
```

**原因：**
在异步的 `startup_event` 中创建了 `AmapMCPServiceSync` 对象，但没有正确初始化 MCP 连接。

### 问题 2：运行时错误
**错误信息：**
```
Cannot run the event loop while another loop is running
```

**原因：**
在 FastAPI 的异步请求处理器 (`process_audio`) 中调用了同步包装器的 `calculate_meeting_point()` 方法，该方法内部使用 `loop.run_until_complete()`，这在已经运行的异步环境中是不允许的。

## ✅ 解决方案

### 1. 修改 `AmapMCPServiceSync` 类

添加了 `async_initialize()` 方法，用于在异步环境中初始化：

```python
async def async_initialize(self):
    """异步初始化（用于 async 环境）"""
    if not self._initialized:
        result = await self.async_service.initialize()
        self._initialized = result
        self._init_attempted = True
    return self._initialized
```

### 2. 修改 `startup_event`

在启动时调用异步初始化：

```python
# 初始化高德 MCP 服务
try:
    amap_service = AmapMCPServiceSync(config, STORAGE_PATH)
    # 在异步环境中使用异步初始化
    await amap_service.async_initialize()
    logger.info("✅ [3/3] 高德 MCP 地图服务初始化成功")
except Exception as e:
    logger.error(f"❌ [3/3] 高德 MCP 服务初始化失败: {str(e)}")
    logger.warning("⚠️  地图服务将在首次调用时初始化")
```

### 3. 修改 `process_audio` 函数

**关键修改：在异步环境中直接使用异步服务**

```python
# ❌ 错误的做法（会导致事件循环冲突）
mcp_result = amap_service.calculate_meeting_point(my_location, friend_location)

# ✅ 正确的做法（在异步环境中使用异步接口）
mcp_result = await amap_service.async_service.calculate_meeting_point(my_location, friend_location)
```

### 4. 增强错误处理

- 添加了 `_init_attempted` 标志，避免重复初始化
- 在 `calculate_meeting_point` 中添加延迟初始化
- 改进了同步/异步环境检测

## 🔧 修复的文件

1. `backend/services/amap_service.py`
   - 添加 `async_initialize()` 方法
   - 改进 `_run_async()` 方法的环境检测
   - 增强 `calculate_meeting_point()` 的初始化逻辑

2. `backend/main.py`
   - 在 `startup_event` 中调用 `await amap_service.async_initialize()`
   - 在 `process_audio` 中改为 `await amap_service.async_service.calculate_meeting_point()`

## 📝 使用指南

### 在异步环境中（FastAPI 路由、startup 事件）

```python
# 初始化
amap_service = AmapMCPServiceSync(config, storage_path)
await amap_service.async_initialize()

# 调用方法
result = await amap_service.async_service.calculate_meeting_point(loc1, loc2)
```

### 在同步环境中（普通函数、脚本）

```python
# 初始化
amap_service = AmapMCPServiceSync(config, storage_path)
amap_service.initialize()

# 调用方法
result = amap_service.calculate_meeting_point(loc1, loc2)
```

## 🎯 关键要点

1. **FastAPI 是异步框架**：所有请求处理器都在异步环境中运行
2. **不能混用同步/异步**：在 `async def` 函数中不能使用 `loop.run_until_complete()`
3. **直接使用异步服务**：在异步环境中，通过 `.async_service` 访问底层异步对象
4. **使用 await**：所有异步方法调用都必须使用 `await`

## 🧪 测试验证

重启后端服务后，应该看到：

```
============================================================
🚀 正在启动会议点推荐助手后端服务...
============================================================
✅ [1/3] ASR 服务初始化成功
✅ [2/3] DeepSeek 服务初始化成功
✅ [3/3] 高德 MCP 地图服务初始化成功
============================================================
🎉 服务启动完成！
============================================================
```

测试完整链路时，应该看到：

```
============================================================
🎬 开始处理新的音频请求 [ID: xxx]
============================================================
📥 [步骤 1/6] 保存音频文件
   ✓ 音频文件已保存
🎤 [步骤 2/6] ASR 语音识别
   ✓ 识别文本: 我在天安门，朋友在故宫
🔍 [步骤 3/6] DeepSeek 槽位提取
   ✓ 我的位置: 天安门
   ✓ 朋友位置: 故宫
🗺️  [步骤 4/6] 高德 MCP 地图服务
   ✓ 推荐相遇点: xxx
💬 [步骤 5/6] DeepSeek 生成语音文本
   ✓ 生成回答: xxx
✅ 请求处理完成
```

## ⚠️ 注意事项

1. **MCP 依赖**：确保已安装 `mcp>=1.14.0`
   ```bash
   pip install mcp>=1.14.0
   ```

2. **API Keys**：确保配置了以下密钥
   - `DASHSCOPE_API_KEY`（百炼平台）
   - `DEEPSEEK_API_KEY`（DeepSeek）
   - `AMAP_MAPS_API_KEY`（高德地图）

3. **网络连接**：MCP 服务需要连接到高德的远程服务器

## 🔍 排查问题

如果仍然有问题，检查：

1. **查看完整的错误日志**（包含堆栈跟踪）
2. **确认 mcp 包已安装**：`pip list | grep mcp`
3. **测试 MCP URL**：确认可以访问 `https://mcp.amap.com/`
4. **检查 API Key**：确认所有 Key 都已正确配置且有效
5. **查看 Storage 日志**：检查 `mcp_request_*.json` 和 `mcp_response_*.json`

## 📚 相关文档

- Python asyncio 文档：https://docs.python.org/3/library/asyncio.html
- FastAPI 异步编程：https://fastapi.tiangolo.com/async/
- MCP 协议文档：（根据实际情况添加）

---

**修复完成时间：** 2026-05-17 15:05  
**版本：** v2.0 - 完整修复异步/同步问题
