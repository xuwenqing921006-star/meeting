from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import logging
from urllib.parse import quote
import json
from contextlib import asynccontextmanager

# 导入服务模块
from services import ASRService, DeepSeekService, AmapMCPServiceSync, TTSService

# 加载环境变量（从 .env 文件读取，不从系统环境变量读取）
load_dotenv()

# 配置日志 - 使用更详细的中文日志格式
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# 从 .env 文件读取配置
config = {
    "PORT": int(os.getenv("PORT", 8013)),
    "STORAGE_PATH": os.getenv("STORAGE_PATH", "./Storage"),
    # 百炼配置
    "DASHSCOPE_API_KEY": os.getenv("DASHSCOPE_API_KEY"),
    "DASHSCOPE_ASR_ENDPOINT": os.getenv("DASHSCOPE_ASR_ENDPOINT"),
    "DASHSCOPE_TTS_ENDPOINT": os.getenv("DASHSCOPE_TTS_ENDPOINT"),
    "ASR_MODEL": os.getenv("ASR_MODEL", "qwen3-asr-flash"),
    "TTS_MODEL": os.getenv("TTS_MODEL", "qwen3-tts-flash"),
    "TTS_VOICE": os.getenv("TTS_VOICE", "Cherry"),
    # DeepSeek 配置
    "DEEPSEEK_API_KEY": os.getenv("DEEPSEEK_API_KEY"),
    "DEEPSEEK_ENDPOINT": os.getenv("DEEPSEEK_ENDPOINT"),
    "DEEPSEEK_MODEL": os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash"),
    # 高德配置
    "AMAP_MAPS_API_KEY": os.getenv("AMAP_MAPS_API_KEY"),
    "AMAP_MCP_URL": os.getenv("AMAP_MCP_URL"),
}

PORT = config["PORT"]
STORAGE_PATH = config["STORAGE_PATH"]

# 确保Storage目录存在
Path(STORAGE_PATH).mkdir(parents=True, exist_ok=True)

# 全局服务变量
asr_service = None
deepseek_service = None
amap_service = None
tts_service = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global asr_service, deepseek_service, amap_service, tts_service
    
    # ========== 启动阶段 ==========
    logger.info("=" * 60)
    logger.info("🚀 正在启动会议点推荐助手后端服务...")
    logger.info("=" * 60)
    
    # 初始化 ASR 服务
    try:
        asr_service = ASRService(config)
        logger.info("✅ [1/4] ASR 服务初始化成功")
    except Exception as e:
        logger.error(f"❌ [1/4] ASR 服务初始化失败: {str(e)}")
        logger.warning("⚠️  ASR 功能将不可用")
    
    # 初始化 DeepSeek 服务
    try:
        deepseek_service = DeepSeekService(config)
        logger.info("✅ [2/4] DeepSeek 服务初始化成功")
    except Exception as e:
        logger.error(f"❌ [2/4] DeepSeek 服务初始化失败: {str(e)}")
        logger.warning("⚠️  槽位提取和回答生成功能将不可用")
    
    # 初始化高德 MCP 服务
    try:
        amap_service = AmapMCPServiceSync(config, STORAGE_PATH)
        # 在异步环境中使用异步初始化
        init_success = await amap_service.async_initialize()
        if init_success:
            logger.info("✅ [3/4] 高德 MCP 地图服务初始化成功")
        else:
            logger.error("❌ [3/4] 高德 MCP 服务初始化失败")
            logger.warning("⚠️  地图服务将在首次调用时初始化")
            amap_service = None
    except Exception as e:
        logger.error(f"❌ [3/4] 高德 MCP 服务初始化失败: {str(e)}")
        logger.warning("⚠️  地图服务将在首次调用时初始化")
        amap_service = None
    
    # 初始化 TTS 服务
    try:
        tts_service = TTSService(config, STORAGE_PATH)
        logger.info("✅ [4/4] TTS 语音合成服务初始化成功")
    except Exception as e:
        logger.error(f"❌ [4/4] TTS 服务初始化失败: {str(e)}")
        logger.warning("⚠️  语音合成功能将不可用")
    
    logger.info("=" * 60)
    logger.info("🎉 服务启动完成！")
    logger.info("=" * 60)
    
    yield  # 应用运行期间
    
    # ========== 关闭阶段 ==========
    logger.info("=" * 60)
    logger.info("🛑 正在关闭服务...")
    logger.info("=" * 60)
    
    # 关闭 MCP 连接
    if amap_service and amap_service._initialized:
        try:
            await amap_service.async_service.close()
            logger.info("✅ MCP 连接已关闭")
        except Exception as e:
            logger.error(f"❌ 关闭 MCP 连接失败: {str(e)}")
    
    logger.info("=" * 60)
    logger.info("👋 服务已关闭")
    logger.info("=" * 60)


app = FastAPI(title="会议点推荐助手后端服务", lifespan=lifespan)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境建议指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Request-ID",
        "X-ASR-Text",
        "X-My-Location",
        "X-Friend-Location",
        "X-Meeting-Point",
        "X-Meeting-Points",
        "X-Answer-Text",
        "X-Result-File"
    ]
)


@app.get("/")
async def root():
    """健康检查接口"""
    return {
        "status": "ok",
        "message": "会议点推荐助手后端服务运行中",
        "version": "2.0.0",
        "services": {
            "asr": "enabled" if asr_service else "disabled",
            "deepseek": "enabled" if deepseek_service else "disabled",
            "amap_mcp": "enabled" if amap_service else "disabled",
            "tts": "enabled" if tts_service else "disabled"
        }
    }


@app.post("/api/process-audio")
async def process_audio(audio: UploadFile = File(...)):
    """
    接收音频文件并处理完整链路
    
    处理流程：
    1. 保存上传的音频文件
    2. ASR 语音识别 - 将音频转为文本
    3. DeepSeek 槽位提取 - 提取位置信息
    4. 高德 MCP 服务 - 计算相遇点
    5. DeepSeek 生成回答 - 生成自然语言
    6. TTS 语音合成 - 生成语音（待实现）
    
    Args:
        audio: 上传的音频文件
        
    Returns:
        处理后的音频文件
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    
    logger.info("=" * 60)
    logger.info(f"🎬 开始处理新的音频请求 [ID: {timestamp}]")
    logger.info("=" * 60)
    
    try:
        # ==================== 步骤 1: 保存音频文件 ====================
        logger.info("📥 [步骤 1/6] 保存音频文件")
        
        original_filename = audio.filename or "recording.webm"
        file_extension = os.path.splitext(original_filename)[1]
        saved_filename = f"audio_{timestamp}{file_extension}"
        save_path = os.path.join(STORAGE_PATH, saved_filename)
        
        with open(save_path, "wb") as buffer:
            content = await audio.read()
            buffer.write(content)
        
        file_size = len(content)
        logger.info(f"   ✓ 音频文件已保存: {saved_filename}")
        logger.info(f"   ✓ 文件大小: {file_size:,} bytes ({file_size/1024:.1f} KB)")
        
        # ==================== 步骤 2: ASR 语音识别 ====================
        logger.info("🎤 [步骤 2/6] ASR 语音识别")
        
        if not asr_service:
            raise HTTPException(status_code=503, detail="ASR 服务未初始化")
        
        asr_result = asr_service.recognize(save_path)
        
        if not asr_result.get("success"):
            error_msg = asr_result.get("error", "未知错误")
            logger.error(f"   ✗ ASR 识别失败: {error_msg}")
            raise HTTPException(status_code=500, detail=f"语音识别失败: {error_msg}")
        
        recognized_text = asr_result.get("text", "")
        logger.info(f"   ✓ 识别文本: {recognized_text}")
        
        # 保存 ASR 结果
        asr_result_filename = f"asr_{timestamp}.json"
        asr_result_path = os.path.join(STORAGE_PATH, asr_result_filename)
        with open(asr_result_path, "w", encoding="utf-8") as f:
            json.dump({
                "audio_file": saved_filename,
                "recognized_text": recognized_text,
                "timestamp": timestamp,
                "asr_result": asr_result
            }, f, ensure_ascii=False, indent=2)
        logger.info(f"   ✓ ASR 结果已保存: {asr_result_filename}")
        
        # ==================== 步骤 3: DeepSeek 槽位提取 ====================
        logger.info("🔍 [步骤 3/6] DeepSeek 槽位提取")
        
        if not deepseek_service:
            raise HTTPException(status_code=503, detail="DeepSeek 服务未初始化")
        
        slot_result = deepseek_service.extract_locations(recognized_text)
        
        if not slot_result.get("success"):
            error_msg = slot_result.get("error", "未知错误")
            logger.error(f"   ✗ 槽位提取失败: {error_msg}")
            raise HTTPException(status_code=500, detail=f"槽位提取失败: {error_msg}")
        
        slots = slot_result.get("slots", {})
        my_location = slots.get("my_location")
        friend_location = slots.get("friend_location")
        confidence = slots.get("confidence", "unknown")
        
        logger.info(f"   ✓ 我的位置: {my_location}")
        logger.info(f"   ✓ 朋友位置: {friend_location}")
        logger.info(f"   ✓ 置信度: {confidence}")
        
        # 保存槽位提取结果
        slot_result_filename = f"slot_{timestamp}.json"
        slot_result_path = os.path.join(STORAGE_PATH, slot_result_filename)
        with open(slot_result_path, "w", encoding="utf-8") as f:
            json.dump({
                "recognized_text": recognized_text,
                "slots": slots,
                "timestamp": timestamp,
                "slot_result": slot_result
            }, f, ensure_ascii=False, indent=2)
        logger.info(f"   ✓ 槽位结果已保存: {slot_result_filename}")
        
        # 验证槽位
        if not my_location or not friend_location:
            logger.warning("   ⚠ 位置信息不完整，无法计算相遇点")
            raise HTTPException(
                status_code=400,
                detail=f"位置信息提取不完整。我的位置: {my_location}, 朋友位置: {friend_location}"
            )
        
        # ==================== 步骤 4: 高德 MCP 服务 ====================
        logger.info("🗺️  [步骤 4/6] 高德 MCP 地图服务")
        
        if not amap_service:
            raise HTTPException(status_code=503, detail="高德 MCP 服务未初始化")
        
        # 在异步环境中，直接使用异步服务
        mcp_result = await amap_service.async_service.calculate_meeting_point(my_location, friend_location)
        
        if not mcp_result.get("success"):
            error_msg = mcp_result.get("error", "未知错误")
            logger.error(f"   ✗ MCP 调用失败: {error_msg}")
            raise HTTPException(status_code=500, detail=f"地图服务调用失败: {error_msg}")
        
        meeting_point = mcp_result.get("meeting_point", {})
        meeting_point_name = meeting_point.get("name", "未知地点")
        meeting_points = mcp_result.get("meeting_points") or mcp_result.get("all_recommendations") or []
        logger.info(f"   ✓ 推荐相遇点: {meeting_point_name}")
        
        # MCP 日志已在 amap_service 中自动保存
        
        # ==================== 步骤 5: DeepSeek 生成回答 ====================
        logger.info("💬 [步骤 5/6] DeepSeek 生成语音文本")
        
        answer_result = deepseek_service.generate_answer(mcp_result)
        
        if not answer_result.get("success"):
            error_msg = answer_result.get("error", "未知错误")
            logger.error(f"   ✗ 回答生成失败: {error_msg}")
            # 使用默认回答
            answer_text = f"建议你们在{meeting_point_name}相遇。"
            logger.warning(f"   ⚠ 使用默认回答: {answer_text}")
        else:
            answer_text = answer_result.get("answer_text", "")
            logger.info(f"   ✓ 生成回答: {answer_text[:50]}...")
        
        # 保存完整处理结果
        final_result_filename = f"result_{timestamp}.json"
        final_result_path = os.path.join(STORAGE_PATH, final_result_filename)
        with open(final_result_path, "w", encoding="utf-8") as f:
            json.dump({
                "timestamp": timestamp,
                "audio_file": saved_filename,
                "recognized_text": recognized_text,
                "slots": slots,
                "meeting_point_info": mcp_result,
                "answer_text": answer_text,
                "files": {
                    "asr": asr_result_filename,
                    "slot": slot_result_filename,
                    "result": final_result_filename
                }
            }, f, ensure_ascii=False, indent=2)
        logger.info(f"   ✓ 最终结果已保存: {final_result_filename}")
        
        # ==================== 步骤 6: TTS 语音合成 ====================
        logger.info("🔊 [步骤 6/6] TTS 语音合成")
        
        if not tts_service:
            logger.error("   ❌ TTS 服务未初始化")
            logger.warning("   ⚠ 返回原音频文件")
            audio_response_path = save_path
        else:
            logger.info(f"   → 待合成文本: {answer_text[:50]}..." if len(answer_text) > 50 else f"   → 待合成文本: {answer_text}")
            
            # 调用 TTS 服务合成语音
            tts_result = tts_service.synthesize(answer_text)
            
            if tts_result.get("success"):
                logger.info(f"   ✓ TTS 合成成功")
                logger.info(f"   ✓ 音频文件: {tts_result['audio_file']}")
                logger.info(f"   ✓ 音频大小: {tts_result['audio_size']:,} bytes ({tts_result['audio_size']/1024:.1f} KB)")
                
                audio_response_path = tts_result["audio_path"]
                
                # 更新最终结果文件，添加 TTS 信息
                with open(final_result_path, "r", encoding="utf-8") as f:
                    final_result_data = json.load(f)
                
                final_result_data["tts"] = {
                    "audio_file": tts_result["audio_file"],
                    "audio_size": tts_result["audio_size"],
                    "model": tts_result["model"],
                    "voice": tts_result["voice"],
                    "usage": tts_result.get("usage", {})
                }
                
                with open(final_result_path, "w", encoding="utf-8") as f:
                    json.dump(final_result_data, f, ensure_ascii=False, indent=2)
                
                logger.info(f"   ✓ TTS 结果已更新到: {final_result_filename}")
            else:
                logger.error(f"   ❌ TTS 合成失败: {tts_result.get('error', 'Unknown error')}")
                logger.warning("   ⚠ 返回原音频文件")
                audio_response_path = save_path
        
        logger.info("=" * 60)
        logger.info(f"✅ 请求处理完成 [ID: {timestamp}]")
        logger.info("=" * 60)
        
        # 返回响应 - 返回合成的语音文件
        # 获取音频文件的 MIME 类型
        audio_extension = os.path.splitext(audio_response_path)[1].lstrip('.')
        if audio_extension == "wav":
            media_type = "audio/wav"
        elif audio_extension == "webm":
            media_type = "audio/webm"
        else:
            media_type = f"audio/{audio_extension}"
        
        return FileResponse(
            path=audio_response_path,
            media_type=media_type,
            filename=f"response.{audio_extension}",
            headers={
                "X-Request-ID": timestamp,
                "X-ASR-Text": quote(recognized_text),
                "X-My-Location": quote(my_location) if my_location else "",
                "X-Friend-Location": quote(friend_location) if friend_location else "",
                "X-Meeting-Point": quote(meeting_point_name),
                "X-Meeting-Points": quote(json.dumps(meeting_points, ensure_ascii=False)),
                "X-Answer-Text": quote(answer_text),
                "X-Result-File": final_result_filename
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("=" * 60)
        logger.error(f"❌ 处理失败 [ID: {timestamp}]")
        logger.error(f"错误信息: {str(e)}")
        logger.error("=" * 60)
        raise HTTPException(status_code=500, detail=f"音频处理失败: {str(e)}")


@app.get("/api/audio-list")
async def list_audio_files():
    """
    列出Storage文件夹中所有已保存的音频文件
    
    Returns:
        音频文件列表
    """
    try:
        files = []
        storage_path = Path(STORAGE_PATH)
        
        for file_path in storage_path.glob("audio_*"):
            if file_path.is_file():
                stat = file_path.stat()
                files.append({
                    "filename": file_path.name,
                    "size": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat()
                })
        
        files.sort(key=lambda x: x["created_at"], reverse=True)
        
        return {
            "count": len(files),
            "files": files
        }
        
    except Exception as e:
        logger.error(f"获取音频文件列表时发生错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取文件列表失败: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
