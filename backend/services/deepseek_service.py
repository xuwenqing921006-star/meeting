import os
import json
import requests
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class DeepSeekService:
    """DeepSeek 槽位提取和文本生成服务"""
    
    # 系统提示：槽位提取
    SLOT_EXTRACTION_SYSTEM_PROMPT = """你是一个地理位置提取专家。从用户的语音转文字内容中，提取出两个人各自的位置信息。

输出 JSON 格式（必须严格遵守）：
{
  "my_location": "我的位置（具体地名）",
  "friend_location": "朋友的位置（具体地名）",
  "confidence": "high/medium/low",
  "note": "备注信息（可选，如果有歧义或不确定的地方说明）"
}

提取规则：
1. 识别"我"、"我在"、"我的位置"等关键词提取 my_location
2. 识别"朋友"、"他在"、"她在"、"对方在"等关键词提取 friend_location  
3. 保留完整的地名（如"北京市朝阳区天安门"），不要只提取部分
4. 如果某个位置不明确或未提及，对应字段设为 null
5. confidence 表示提取的置信度：
   - high: 明确提到了两个位置
   - medium: 位置信息不完整或有歧义
   - low: 位置信息不明确
6. 如果有多种理解方式，选择最合理的一种，并在 note 中说明"""

    # 系统提示：回答生成
    ANSWER_GENERATION_SYSTEM_PROMPT = """你是一个友好的相遇点推荐助手。根据高德地图返回的相遇点信息，生成一段自然、口语化的语音播报文本。

要求：
1. 语言要简洁明了，适合语音播报
2. 如果存在 meeting_points 或 all_recommendations，请推荐多家候选店，优先给出 3 家，最多 5 家
3. 每家候选店都要包含具体店名；如有地址，可以简要带上地址
4. 语气要友好、自然
5. 不要包含过多技术细节
6. 不要把经纬度坐标当作推荐地点
7. 字数控制在 120-220 字"""

    def __init__(self, config: Dict[str, str]):
        """
        初始化 DeepSeek 服务
        
        Args:
            config: 配置字典
        """
        self.api_key = config.get("DEEPSEEK_API_KEY")
        self.endpoint = config.get("DEEPSEEK_ENDPOINT", "https://api.deepseek.com/chat/completions")
        self.model = config.get("DEEPSEEK_MODEL", "deepseek-v4-flash")
        
        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY 未配置")
        
        # 清除代理环境变量
        self._clear_proxy_env()
        
        logger.info(f"✅ DeepSeek 服务初始化完成，模型：{self.model}")
    
    def _clear_proxy_env(self):
        """清除所有代理环境变量"""
        proxy_vars = [
            'HTTP_PROXY', 'HTTPS_PROXY', 
            'http_proxy', 'https_proxy',
            'ALL_PROXY', 'all_proxy'
        ]
        for var in proxy_vars:
            if var in os.environ:
                os.environ.pop(var)
                logger.debug(f"已清除代理环境变量: {var}")
    
    def _call_api(
        self,
        messages: list,
        temperature: float = 0.3,
        max_tokens: int = 500,
        response_format: Optional[Dict] = None
    ) -> Dict:
        """
        调用 DeepSeek API
        
        Args:
            messages: 消息列表
            temperature: 采样温度
            max_tokens: 最大生成 token 数
            response_format: 响应格式（如 JSON 模式）
            
        Returns:
            API 响应结果
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "thinking": {"type": "disabled"},  # 关闭思考模式，提高速度
            "stream": False
        }
        
        if response_format:
            data["response_format"] = response_format
        
        logger.debug(f"📤 DeepSeek 请求: {json.dumps(data, ensure_ascii=False)}")
        
        try:
            response = requests.post(
                self.endpoint,
                headers=headers,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            result = response.json()
            
            logger.debug(f"📥 DeepSeek 响应: {json.dumps(result, ensure_ascii=False)}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ DeepSeek API 请求失败: {str(e)}")
            raise
    
    def extract_locations(self, recognized_text: str) -> Dict:
        """
        从识别的文本中提取位置槽位
        
        Args:
            recognized_text: ASR 识别的文本
            
        Returns:
            槽位提取结果字典
        """
        try:
            logger.info(f"🔍 开始槽位提取，文本: {recognized_text}")
            
            messages = [
                {
                    "role": "system",
                    "content": self.SLOT_EXTRACTION_SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": f"请从以下文本中提取位置信息：\n\n{recognized_text}"
                }
            ]
            
            result = self._call_api(
                messages=messages,
                temperature=0.3,
                max_tokens=200,
                response_format={"type": "json_object"}
            )
            
            # 提取响应内容
            content = result["choices"][0]["message"]["content"]
            slots = json.loads(content)
            
            logger.info(f"✅ 槽位提取成功: {json.dumps(slots, ensure_ascii=False)}")
            
            return {
                "success": True,
                "slots": slots,
                "usage": result.get("usage", {}),
                "model": result.get("model"),
                "raw_response": result
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ 槽位提取失败：JSON 解析错误 - {str(e)}")
            return {
                "success": False,
                "error": f"JSON 解析失败: {str(e)}",
                "raw_content": content if 'content' in locals() else None
            }
        
        except Exception as e:
            logger.error(f"❌ 槽位提取失败: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def generate_answer(self, meeting_point_info: Dict) -> Dict:
        """
        根据高德地图返回的相遇点信息生成自然语言回答
        
        Args:
            meeting_point_info: 相遇点信息（来自高德 MCP）
            
        Returns:
            生成的回答文本
        """
        try:
            logger.info("💬 开始生成回答")
            
            # 构造用户提示
            user_prompt = f"""根据以下相遇点信息，生成一段自然的语音播报文本：

{json.dumps(meeting_point_info, ensure_ascii=False, indent=2)}

请用口语化的方式告诉用户多个可选的具体店名，不要只推荐一家。"""
            
            messages = [
                {
                    "role": "system",
                    "content": self.ANSWER_GENERATION_SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ]
            
            result = self._call_api(
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
            
            # 提取回答文本
            answer_text = result["choices"][0]["message"]["content"]
            
            logger.info(f"✅ 回答生成成功，长度: {len(answer_text)} 字")
            
            return {
                "success": True,
                "answer_text": answer_text,
                "usage": result.get("usage", {}),
                "model": result.get("model"),
                "raw_response": result
            }
            
        except Exception as e:
            logger.error(f"❌ 回答生成失败: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
