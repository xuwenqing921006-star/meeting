import os
import json
import logging
import asyncio
from typing import Dict, Optional, Any
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class AmapMCPService:
    """高德地图 MCP 服务客户端"""
    
    def __init__(self, config: Dict[str, str], storage_path: str):
        """
        初始化高德 MCP 服务
        
        Args:
            config: 配置字典
            storage_path: 日志存储路径
        """
        self.api_key = config.get("AMAP_MAPS_API_KEY")
        self.mcp_url = config.get("AMAP_MCP_URL")
        self.storage_path = storage_path
        
        if not self.api_key:
            raise ValueError("AMAP_MAPS_API_KEY 未配置")
        
        # 如果没有配置完整 URL，使用 API Key 拼接
        if not self.mcp_url:
            self.mcp_url = f"https://mcp.amap.com/mcp?key={self.api_key}"
        
        self.tools = []
        self._session_context = None
        self._streams_context = None
        self._session = None  # 存储 MCP session
        
        logger.info(f"✅ 高德 MCP 服务初始化完成")
        logger.info(f"📍 MCP URL: {self.mcp_url.split('?')[0]}?key=***")
    
    async def initialize(self):
        """初始化 MCP 连接（建立长连接）"""
        try:
            logger.info("🔗 正在连接高德 MCP 服务...")
            
            # 动态导入 mcp 模块
            try:
                from mcp import ClientSession
                from mcp.client.streamable_http import streamable_http_client
            except ImportError:
                logger.error("❌ mcp 模块未安装，请运行: pip install mcp")
                raise ValueError("mcp 模块未安装")
            
            # 建立持久连接
            self._streams_context = streamable_http_client(self.mcp_url)
            streams = await self._streams_context.__aenter__()
            read_stream, write_stream, *_ = streams
            
            self._session_context = ClientSession(read_stream, write_stream)
            self._session = await self._session_context.__aenter__()
            
            # 初始化
            await self._session.initialize()
            logger.info("✅ MCP 连接初始化成功")
            
            # 获取工具列表
            tools_response = await self._session.list_tools()
            self.tools = tools_response.tools if hasattr(tools_response, 'tools') else []
            
            logger.info(f"📋 可用工具列表 ({len(self.tools)} 个):")
            for tool in self.tools[:5]:  # 只显示前 5 个
                logger.info(f"   - {tool.name}")
            if len(self.tools) > 5:
                logger.info(f"   ... 还有 {len(self.tools) - 5} 个工具")
            
            return True
                    
        except Exception as e:
            logger.error(f"❌ MCP 连接失败: {str(e)}", exc_info=True)
            return False
    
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
    
    def _save_mcp_log(self, log_type: str, data: Dict, timestamp: str):
        """
        保存 MCP 调用日志
        
        Args:
            log_type: 日志类型（request/response）
            data: 日志数据
            timestamp: 时间戳
        """
        try:
            log_filename = f"mcp_{log_type}_{timestamp}.json"
            log_path = os.path.join(self.storage_path, log_filename)
            
            with open(log_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.debug(f"💾 MCP 日志已保存: {log_filename}")
            
        except Exception as e:
            logger.error(f"❌ 保存 MCP 日志失败: {str(e)}")
    
    async def call_tool(self, tool_name: str, arguments: Dict) -> Dict:
        """
        调用 MCP 工具
        
        Args:
            tool_name: 工具名称
            arguments: 工具参数
            
        Returns:
            工具调用结果
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        
        try:
            logger.info(f"🔧 调用 MCP 工具: {tool_name}")
            logger.info(f"📝 参数: {json.dumps(arguments, ensure_ascii=False)}")
            
            # 保存请求日志
            request_log = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "arguments": arguments
            }
            self._save_mcp_log("request", request_log, timestamp)
            
            # 检查 session 是否已初始化
            if not self._session:
                raise RuntimeError("MCP session 未初始化，请先调用 initialize()")
            
            # 调用工具
            result = await self._session.call_tool(tool_name, arguments=arguments)
            
            # 解析结果
            if hasattr(result, 'content'):
                content = result.content
                if isinstance(content, list) and len(content) > 0:
                    result_data = content[0].text if hasattr(content[0], 'text') else str(content[0])
                else:
                    result_data = str(content)
            else:
                result_data = str(result)
            
            # 尝试解析为 JSON
            try:
                result_json = json.loads(result_data) if isinstance(result_data, str) else result_data
            except:
                result_json = {"raw_result": result_data}
            
            logger.info(f"✅ MCP 工具调用成功")
            logger.debug(f"📦 返回数据: {json.dumps(result_json, ensure_ascii=False)[:200]}...")
            
            # 保存响应日志
            response_log = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "success": True,
                "result": result_json
            }
            self._save_mcp_log("response", response_log, timestamp)
            
            return {
                "success": True,
                "result": result_json,
                "raw_result": result_data
            }
            
        except Exception as e:
            logger.error(f"❌ MCP 工具调用失败: {str(e)}", exc_info=True)
            
            # 保存错误日志
            error_log = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "success": False,
                "error": str(e)
            }
            self._save_mcp_log("response", error_log, timestamp)
            
            return {
                "success": False,
                "error": str(e)
            }
    
    async def geocode(self, address: str, city: Optional[str] = None) -> Dict:
        """
        地理编码：地址转经纬度
        
        Args:
            address: 地址
            city: 城市（可选）
            
        Returns:
            包含经纬度的结果
        """
        arguments = {"address": address}
        if city:
            arguments["city"] = city
        
        return await self.call_tool("maps_geo", arguments)
    
    async def search_poi(self, keywords: str, city: Optional[str] = None, location: Optional[str] = None,
                         radius: int = 6000) -> Dict:
        """
        POI 周边搜索
        
        Args:
            keywords: 关键词
            city: 城市（可选，仅在没有坐标时备用）
            location: 中心点坐标，格式 "经度,纬度"（周边搜索必填）
            radius: 搜索半径，单位米，默认 6000 米
            
        Returns:
            POI 搜索结果
        """
        if location:
            arguments = {"keywords": keywords, "location": location, "radius": str(radius)}
            logger.info(f"      使用周边搜索: 中心点={location}, 半径={radius}米")
            return await self.call_tool("maps_around_search", arguments)

        arguments = {"keywords": keywords}
        if city:
            # 没有坐标时，使用城市搜索作为备用
            arguments["city"] = city
            arguments["citylimit"] = True
            logger.info(f"      使用城市搜索: 城市={city}")

        return await self.call_tool("maps_text_search", arguments)
    
    async def calculate_meeting_point(self, location1: str, location2: str) -> Dict:
        """
        计算两个位置的推荐相遇点
        
        这是一个综合方法，会：
        1. 将两个地址转为经纬度
        2. 计算中点经纬度
        3. 在中点附近搜索约会地点
        
        Args:
            location1: 位置1
            location2: 位置2
            
        Returns:
            相遇点推荐结果
        """
        try:
            logger.info(f"🗺️ 计算相遇点: {location1} ←→ {location2}")
            
            # 1. 地理编码：获取两个位置的经纬度
            logger.info("📍 第一步：地理编码")
            geo1 = await self.geocode(location1)
            geo2 = await self.geocode(location2)
            
            if not geo1.get("success") or not geo2.get("success"):
                return {
                    "success": False,
                    "error": "地理编码失败",
                    "geo1": geo1,
                    "geo2": geo2
                }
            
            # 2. 解析经纬度信息
            logger.info("📍 第二步：解析经纬度")
            
            geo1_results = geo1.get("result", {}).get("results", [])
            geo2_results = geo2.get("result", {}).get("results", [])
            
            if not geo1_results or not geo2_results:
                return {
                    "success": False,
                    "error": "地理编码结果为空",
                    "geo1": geo1,
                    "geo2": geo2
                }
            
            # 选择最相关的结果（通常是第一个）
            location1_data = geo1_results[0]
            location2_data = geo2_results[0]
            
            # 解析经纬度字符串 "经度,纬度"
            location1_coords = location1_data.get("location", "").split(",")
            location2_coords = location2_data.get("location", "").split(",")
            
            if len(location1_coords) != 2 or len(location2_coords) != 2:
                return {
                    "success": False,
                    "error": "经纬度格式错误",
                    "location1_coords": location1_coords,
                    "location2_coords": location2_coords
                }
            
            lng1, lat1 = float(location1_coords[0]), float(location1_coords[1])
            lng2, lat2 = float(location2_coords[0]), float(location2_coords[1])
            
            logger.info(f"   ✓ 位置1: {location1} ({lng1}, {lat1})")
            logger.info(f"   ✓ 位置2: {location2} ({lng2}, {lat2})")
            
            # 3. 计算中点经纬度（简单平均）
            logger.info("📍 第三步：计算中点")
            mid_lng = (lng1 + lng2) / 2
            mid_lat = (lat1 + lat2) / 2
            
            logger.info(f"   ✓ 中点坐标: ({mid_lng}, {mid_lat})")
            
            # 4. 在中点附近搜索约会地点
            logger.info("📍 第四步：搜索约会地点")
            
            # 使用中点坐标进行周边搜索
            midpoint_location = f"{mid_lng},{mid_lat}"
            logger.info(f"   ✓ 中点坐标: {midpoint_location}")
            
            search_radius = 6000
            logger.info(f"   ✓ 搜索半径: {search_radius} 米")

            # 从两个位置的城市信息中选择一个作为备用搜索城市
            city = location1_data.get("city") or location2_data.get("city")

            # 基于中点坐标搜索 6 公里内适合约会的地点
            search_keywords = ["咖啡厅", "餐厅"]
            poi_results = []
            
            for keyword in search_keywords:
                try:
                    logger.info(f"   - 搜索: {keyword}")
                    poi = await self.search_poi(
                        keywords=keyword,
                        location=midpoint_location,
                        radius=search_radius
                    )
                    
                    if poi.get("success"):
                        poi_data = poi.get("result", {})
                        
                        # 兼容不同的返回格式
                        if isinstance(poi_data, dict):
                            pois = poi_data.get("pois", [])
                        elif isinstance(poi_data, list):
                            pois = poi_data
                        else:
                            # 如果是字符串，尝试解析
                            import json
                            try:
                                parsed = json.loads(str(poi_data))
                                pois = parsed.get("pois", []) if isinstance(parsed, dict) else []
                            except:
                                logger.warning(f"   ⚠️ 无法解析 POI 数据格式: {type(poi_data)}")
                                pois = []
                        
                        # 周边搜索结果已由高德按附近 POI 返回，取前 3 个候选。
                        for poi_item in pois[:3]:
                            if not isinstance(poi_item, dict):
                                continue
                            
                            poi_name = poi_item.get("name", "")
                            poi_address = poi_item.get("address", "")
                            
                            if poi_name:  # 只要有名称就添加
                                poi_results.append({
                                    "name": poi_name,
                                    "type": keyword,
                                    "address": poi_address,
                                    "poi_id": poi_item.get("id", "")
                                })
                                logger.info(f"     ✓ 找到: {poi_name}")
                except Exception as e:
                    logger.warning(f"   ⚠️ 搜索 {keyword} 失败: {str(e)}")
                    continue
            
            recommendations = poi_results[:5]

            # 选择 6 公里内第一个找到的地点作为首选，同时返回多家候选。
            if poi_results:
                recommended_poi = recommendations[0]
                logger.info(f"   ✓ 推荐相遇点: {recommended_poi.get('name')} ({recommended_poi.get('type')})")
                logger.info(f"   ✓ 地址: {recommended_poi.get('address')}")
                logger.info(f"   ✓ 候选店铺数量: {len(recommendations)}")
                
                return {
                    "success": True,
                    "location1": {
                        "name": location1,
                        "city": location1_data.get("city"),
                        "district": location1_data.get("district"),
                        "coordinates": {
                            "longitude": lng1,
                            "latitude": lat1
                        }
                    },
                    "location2": {
                        "name": location2,
                        "city": location2_data.get("city"),
                        "district": location2_data.get("district"),
                        "coordinates": {
                            "longitude": lng2,
                            "latitude": lat2
                        }
                    },
                    "midpoint": {
                        "coordinates": {
                            "longitude": mid_lng,
                            "latitude": mid_lat
                        }
                    },
                    "meeting_point": {
                        "name": recommended_poi.get("name"),
                        "type": recommended_poi.get("type"),
                        "address": recommended_poi.get("address"),
                        "poi_id": recommended_poi.get("poi_id"),
                        "reason": f"位于两地地理中点约{search_radius // 1000}公里范围内，是{recommended_poi.get('type')}，适合见面"
                    },
                    "meeting_points": recommendations,
                    "all_recommendations": poi_results[:10]
                }
            else:
                logger.warning("   ⚠️ 中点6公里内未搜索到咖啡厅或餐厅")
                
                return {
                    "success": True,
                    "location1": {
                        "name": location1,
                        "city": location1_data.get("city"),
                        "coordinates": {
                            "longitude": lng1,
                            "latitude": lat1
                        }
                    },
                    "location2": {
                        "name": location2,
                        "city": location2_data.get("city"),
                        "coordinates": {
                            "longitude": lng2,
                            "latitude": lat2
                        }
                    },
                    "midpoint": {
                        "coordinates": {
                            "longitude": mid_lng,
                            "latitude": mid_lat
                        }
                    },
                    "meeting_point": {
                        "name": "未找到6公里内适合约会的咖啡厅或餐厅",
                        "reason": "已基于两地地理中点搜索6公里范围，但高德地图未返回可推荐店铺"
                    }
                }
            
        except Exception as e:
            logger.error(f"❌ 计算相遇点失败: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }


# 同步包装器（用于在非异步环境中调用）
class AmapMCPServiceSync:
    """高德 MCP 服务的同步包装器"""
    
    def __init__(self, config: Dict[str, str], storage_path: str):
        self.async_service = AmapMCPService(config, storage_path)
        self._initialized = False
        self._init_attempted = False
    
    def _run_async(self, coro):
        """运行异步协程"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 如果在异步环境中，不能使用 run_until_complete
                raise RuntimeError("Cannot use sync wrapper in async context. Use async_service directly.")
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(coro)
    
    async def async_initialize(self):
        """异步初始化（用于 async 环境）"""
        if not self._initialized:
            result = await self.async_service.initialize()
            self._initialized = result
            self._init_attempted = True
        return self._initialized
    
    def initialize(self):
        """同步初始化（用于 sync 环境）"""
        if not self._initialized and not self._init_attempted:
            try:
                result = self._run_async(self.async_service.initialize())
                self._initialized = result
                self._init_attempted = True
            except RuntimeError as e:
                logger.warning(f"⚠️ 无法在当前环境初始化 MCP：{str(e)}")
                logger.info("💡 提示：MCP 将在首次调用时初始化")
                self._init_attempted = True
        return self._initialized
    
    def calculate_meeting_point(self, location1: str, location2: str) -> Dict:
        """计算相遇点（同步版本）"""
        # 如果还没初始化，尝试初始化
        if not self._initialized and not self._init_attempted:
            self.initialize()
        
        # 如果初始化失败，尝试在调用时初始化
        if not self._initialized:
            try:
                init_result = self._run_async(self.async_service.initialize())
                self._initialized = init_result
            except Exception as e:
                logger.error(f"❌ MCP 初始化失败: {str(e)}")
                return {
                    "success": False,
                    "error": f"MCP 服务未初始化: {str(e)}"
                }
        
        return self._run_async(
            self.async_service.calculate_meeting_point(location1, location2)
        )
