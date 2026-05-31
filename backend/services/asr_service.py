import os
import base64
import requests
import logging
from typing import Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ASRService:
    """阿里云百炼平台 ASR 语音识别服务"""
    
    def __init__(self, config: Dict[str, str]):
        """
        初始化 ASR 服务
        
        Args:
            config: 配置字典，包含 API Key、端点等信息
        """
        self.api_key = config.get("DASHSCOPE_API_KEY")
        self.endpoint = config.get("DASHSCOPE_ASR_ENDPOINT")
        self.model = config.get("ASR_MODEL", "qwen3-asr-flash")
        
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY 未配置")
        if not self.endpoint:
            raise ValueError("DASHSCOPE_ASR_ENDPOINT 未配置")
        
        # 清除代理环境变量，避免网络请求失败
        self._clear_proxy_env()
        
        logger.info(f"ASR 服务初始化完成，模型：{self.model}")
    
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
    
    def _audio_to_base64(self, audio_path: str) -> str:
        """
        将音频文件转换为 Base64 编码
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            Base64 编码的字符串
        """
        with open(audio_path, "rb") as audio_file:
            audio_bytes = audio_file.read()
            base64_audio = base64.b64encode(audio_bytes).decode("utf-8")
        return base64_audio
    
    def _get_mime_type(self, file_path: str) -> str:
        """
        根据文件扩展名获取 MIME 类型
        
        Args:
            file_path: 文件路径
            
        Returns:
            MIME 类型字符串
        """
        ext = Path(file_path).suffix.lower()
        mime_types = {
            ".webm": "audio/webm",
            ".wav": "audio/wav",
            ".mp3": "audio/mp3",
            ".mpeg": "audio/mpeg",
            ".m4a": "audio/m4a"
        }
        return mime_types.get(ext, "audio/webm")
    
    def recognize(
        self, 
        audio_path: str, 
        language: Optional[str] = None,
        enable_itn: bool = False
    ) -> Dict:
        """
        识别音频文件中的语音内容
        
        Args:
            audio_path: 音频文件路径
            language: 语言代码（如 "zh"、"en"），不填则自动识别
            enable_itn: 是否启用文本正则化
            
        Returns:
            识别结果字典，包含 text（识别文本）、success（是否成功）等字段
        """
        try:
            logger.info(f"开始识别音频: {audio_path}")
            
            # 检查文件是否存在
            if not os.path.exists(audio_path):
                raise FileNotFoundError(f"音频文件不存在: {audio_path}")
            
            # 检查文件大小（不超过 10MB）
            file_size = os.path.getsize(audio_path)
            max_size = 10 * 1024 * 1024  # 10MB
            if file_size > max_size:
                raise ValueError(f"音频文件过大: {file_size} bytes，最大支持 {max_size} bytes")
            
            logger.info(f"音频文件大小: {file_size} bytes")
            
            # 将音频转换为 Base64
            base64_audio = self._audio_to_base64(audio_path)
            mime_type = self._get_mime_type(audio_path)
            
            # 构造 Data URL
            data_url = f"data:{mime_type};base64,{base64_audio}"
            
            # 构造请求体
            request_body = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "input_audio",
                                "input_audio": {
                                    "data": data_url
                                }
                            }
                        ]
                    }
                ],
                "stream": False
            }
            
            # 添加 ASR 选项
            asr_options = {"enable_itn": enable_itn}
            if language:
                asr_options["language"] = language
            
            if asr_options:
                request_body["asr_options"] = asr_options
            
            # 构造请求头
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # 发送请求
            logger.info(f"发送 ASR 请求到: {self.endpoint}")
            response = requests.post(
                self.endpoint,
                headers=headers,
                json=request_body,
                timeout=60
            )
            
            # 检查响应状态
            response.raise_for_status()
            
            # 解析响应
            result = response.json()
            
            # 提取识别文本
            if "choices" in result and len(result["choices"]) > 0:
                text = result["choices"][0]["message"]["content"]
                logger.info(f"ASR 识别成功，文本长度: {len(text)}")
                
                return {
                    "success": True,
                    "text": text,
                    "usage": result.get("usage", {}),
                    "model": result.get("model", self.model),
                    "raw_response": result
                }
            else:
                logger.error(f"ASR 响应格式异常: {result}")
                return {
                    "success": False,
                    "error": "响应格式异常",
                    "raw_response": result
                }
        
        except requests.exceptions.Timeout:
            logger.error("ASR 请求超时")
            return {
                "success": False,
                "error": "请求超时"
            }
        
        except requests.exceptions.RequestException as e:
            logger.error(f"ASR 网络请求失败: {str(e)}")
            return {
                "success": False,
                "error": f"网络请求失败: {str(e)}"
            }
        
        except Exception as e:
            logger.error(f"ASR 识别失败: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def save_result(self, result: Dict, output_path: str) -> bool:
        """
        保存 ASR 识别结果到文件
        
        Args:
            result: 识别结果字典
            output_path: 输出文件路径
            
        Returns:
            是否保存成功
        """
        try:
            import json
            
            # 确保输出目录存在
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            
            # 保存为 JSON 格式
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            
            logger.info(f"ASR 结果已保存到: {output_path}")
            return True
        
        except Exception as e:
            logger.error(f"保存 ASR 结果失败: {str(e)}")
            return False
