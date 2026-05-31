# 问题解决：安装 MCP 模块

## 🐛 问题

**错误日志：**
```
2026-05-17 15:13:08 [ERROR] ❌ mcp 模块未安装，请运行: pip install mcp
ModuleNotFoundError: No module named 'mcp'
```

**调用时错误：**
```
RuntimeError: MCP session 未初始化，请先调用 initialize()
```

## 🔍 根本原因

**`mcp` Python 包没有安装**，导致：
1. 无法导入 `from mcp import ClientSession`
2. MCP 服务初始化失败
3. 但代码错误地显示了"初始化成功"（已修复）

## ✅ 解决方案

### 步骤 1: 安装 mcp 模块

在虚拟环境中安装：

```bash
# 确保在正确的虚拟环境中
cd backend
pip install mcp
```

或者使用 requirements.txt：

```bash
pip install -r requirements.txt
```

### 步骤 2: 验证安装

```bash
pip list | grep mcp
```

应该看到：
```
mcp    1.14.0  (或更高版本)
```

### 步骤 3: 修复代码逻辑

已修改 `main.py`，现在会正确检查初始化状态：

```python
# 初始化高德 MCP 服务
try:
    amap_service = AmapMCPServiceSync(config, STORAGE_PATH)
    init_success = await amap_service.async_initialize()
    if init_success:
        logger.info("✅ [3/3] 高德 MCP 地图服务初始化成功")
    else:
        logger.error("❌ [3/3] 高德 MCP 服务初始化失败")
        amap_service = None  # 设置为 None
except Exception as e:
    logger.error(f"❌ [3/3] 高德 MCP 服务初始化失败: {str(e)}")
    amap_service = None
```

### 步骤 4: 重启服务

```bash
# 停止当前服务（Ctrl+C）
# 重新启动
python main.py
```

## 🎯 预期结果

安装 mcp 后，启动日志应该显示：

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
   - maps_direction_walking
   - maps_direction_driving
   ... 还有 7 个工具
✅ [3/3] 高德 MCP 地图服务初始化成功
============================================================
🎉 服务启动完成！
============================================================
```

## 📦 关于 mcp 包

### 什么是 mcp？

MCP (Model Context Protocol) 是一个协议，用于大语言模型与外部工具的标准化通信。

- **PyPI 包名**：`mcp`
- **版本要求**：`>= 1.14.0`
- **用途**：连接和调用高德地图 MCP 服务

### 安装选项

```bash
# 安装最新版本
pip install mcp

# 安装指定版本
pip install mcp>=1.14.0

# 从 requirements.txt 安装
pip install -r requirements.txt
```

### 依赖说明

`requirements.txt` 中已包含：
```
mcp>=1.14.0
```

如果之前安装依赖时遗漏了，重新运行 `pip install -r requirements.txt` 即可。

## ⚠️ 常见问题

### Q1: pip install mcp 失败

**可能原因：**
- 网络连接问题
- pip 源不可用

**解决方案：**
```bash
# 使用国内镜像
pip install mcp -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或使用阿里云镜像
pip install mcp -i https://mirrors.aliyun.com/pypi/simple/
```

### Q2: 安装后仍然报错

**检查步骤：**
1. 确认虚拟环境已激活
2. 检查 Python 版本（需要 3.11+）
3. 重启终端/IDE
4. 重新安装

```bash
pip uninstall mcp
pip install mcp>=1.14.0
```

### Q3: 找不到 mcp 包

**如果 PyPI 上没有 mcp 包，可能需要：**
1. 检查包名是否正确
2. 查看是否有其他名称（如 `model-context-protocol`）
3. 参考高德 MCP 文档获取正确的安装方式

## 🔍 验证安装

### 测试导入

```python
python -c "from mcp import ClientSession; print('MCP 安装成功！')"
```

### 查看版本

```bash
pip show mcp
```

## 📝 总结

1. ✅ **问题**：mcp 模块未安装
2. ✅ **解决**：`pip install mcp`
3. ✅ **修复**：代码现在会正确检查初始化状态
4. ✅ **验证**：重启服务，查看启动日志

---

**更新时间：** 2026-05-17 15:20  
**版本：** v4.0 - 修复模块安装检查
