import os
import json
import requests
import logging
from typing import Dict, Optional
from datetime import datetime
import base64

logger = logging.getLogger(__name__)


class TTSService:
    """阿里云百炼平台 TTS 语音合成服务"""
    
    def __init__(self, config: Dict[str, str], storage_path: str):
        """
        初始化 TTS 服务
        
        Args:
            config: 配置字典
            storage_path: 音频存储路径
        """
        self.api_key = config.get("DASHSCOPE_API_KEY")
        self.endpoint = config.get("DASHSCOPE_TTS_ENDPOINT")
        self.model = config.get("TTS_MODEL", "qwen3-tts-flash")
        self.voice = config.get("TTS_VOICE", "Cherry")
        self.storage_path = storage_path
        
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY 未配置")
        if not self.endpoint:
            raise ValueError("DASHSCOPE_TTS_ENDPOINT 未配置")
        
        # 清除代理环境变量
        self._clear_proxy_env()
        
        logger.info(f"✅ TTS 服务初始化完成，模型：{self.model}，音色：{self.voice}")
    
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
    
    def synthesize(self, text: str, save_filename: Optional[str] = None) -> Dict:
        """
        将文本合成为语音
        
        Args:
            text: 要合成的文本内容
            save_filename: 保存的文件名（可选，默认自动生成）
            
        Returns:
            合成结果字典，包含音频文件路径、成功状态等
        """
        try:
            logger.info(f"🔊 开始 TTS 语音合成，文本长度: {len(text)} 字")
            logger.debug(f"合成文本: {text[:50]}...")
            
            # 构造请求头
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # 构造请求体（非流式输出）
            data = {
                "model": self.model,
                "input": {
                    "text": text,
                    "voice": self.voice,
                    "language_type": "Chinese"  # 建议与文本语种一致
                }
            }
            
            logger.debug(f"📤 TTS 请求: {json.dumps(data, ensure_ascii=False)}")
            
            # 发送请求
            response = requests.post(
                self.endpoint,
                headers=headers,
                json=data,
                timeout=60
            )
            
            response.raise_for_status()
            result = response.json()
            
            logger.debug(f"📥 TTS 响应: {json.dumps(result, ensure_ascii=False)[:200]}...")
            
            # 检查响应格式
            if "output" not in result or "audio" not in result["output"]:
                logger.error(f"❌ TTS 响应格式异常: {result}")
                return {
                    "success": False,
                    "error": "响应格式异常",
                    "raw_response": result
                }
            
            # 提取音频 URL
            audio_url = result["output"]["audio"].get("url")
            if not audio_url:
                logger.error(f"❌ TTS 响应中没有音频 URL")
                return {
                    "success": False,
                    "error": "未获取到音频 URL",
                    "raw_response": result
                }
            
            logger.info(f"✅ TTS 合成成功，音频 URL: {audio_url[:50]}...")
            
            # 下载音频文件
            audio_filename = save_filename or f"tts_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.wav"
            audio_path = os.path.join(self.storage_path, audio_filename)
            
            logger.info(f"📥 开始下载音频文件到: {audio_filename}")
            
            audio_response = requests.get(audio_url, timeout=30)
            audio_response.raise_for_status()
            
            with open(audio_path, "wb") as f:
                f.write(audio_response.content)
            
            audio_size = len(audio_response.content)
            logger.info(f"✅ 音频文件下载成功，大小: {audio_size:,} bytes ({audio_size/1024:.1f} KB)")
            
            # 保存 TTS 结果信息
            tts_info_filename = audio_filename.replace(".wav", "_info.json")
            tts_info_path = os.path.join(self.storage_path, tts_info_filename)
            
            tts_info = {
                "text": text,
                "audio_file": audio_filename,
                "audio_size": audio_size,
                "audio_url": audio_url,
                "model": self.model,
                "voice": self.voice,
                "usage": result.get("usage", {}),
                "timestamp": datetime.now().isoformat()
            }
            
            with open(tts_info_path, "w", encoding="utf-8") as f:
                json.dump(tts_info, f, ensure_ascii=False, indent=2)
            
            logger.info(f"💾 TTS 信息已保存: {tts_info_filename}")
            
            return {
                "success": True,
                "audio_file": audio_filename,
                "audio_path": audio_path,
                "audio_size": audio_size,
                "audio_url": audio_url,
                "text_length": len(text),
                "usage": result.get("usage", {}),
                "model": self.model,
                "voice": self.voice,
                "raw_response": result
            }
            
        except requests.exceptions.Timeout:
            logger.error("❌ TTS 请求超时")
            return {
                "success": False,
                "error": "请求超时"
            }
        
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ TTS 网络请求失败: {str(e)}")
            return {
                "success": False,
                "error": f"网络请求失败: {str(e)}"
            }
        
        except Exception as e:
            logger.error(f"❌ TTS 合成失败: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def synthesize_streaming(self, text: str) -> Dict:
        """
        流式语音合成（可选功能，用于实时播放）
        
        Args:
            text: 要合成的文本
            
        Returns:
            流式音频数据
            
        Note:
            这是高级功能，需要更复杂的前端支持
            当前版本暂不实现
        """
        logger.warning("⚠️ 流式 TTS 暂未实现")
        return {
            "success": False,
            "error": "流式 TTS 功能暂未实现"
        }
