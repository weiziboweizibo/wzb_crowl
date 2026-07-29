"""网盘（Cloud Drive）服务端 FastAPI 路由

端点：
- POST   /cloud_drive/upload/{filename}    上传：接收 zstd-15 流，服务端解压 + zstd-22 重新压缩存储
- GET    /cloud_drive/list                  列出所有文件
- GET    /cloud_drive/download/{file_id}    下载：直接流式传输 zstd-22 文件（客户端用 Range 并行下载）
- DELETE /cloud_drive/{file_id}             删除文件
- PATCH  /cloud_drive/{file_id}             重命名文件
- POST   /cloud_drive/clear                 清空网盘（删除所有文件和临时文件）
- GET    /cloud_drive/quota                 配额 / 使用情况
- GET    /cloud_drive/health                健康检查

认证：所有端点都需要 X-API-Key 请求头（由 APIKeyMiddleware 统一校验）
"""
import asyncio
import time
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safety import get_logger
from . import storage

logger = get_logger("cloud_drive.router")

router = APIRouter()


# ============ 请求模型 ============

class RenameRequest(BaseModel):
    new_filename: str


# ============ 路由 ============

@router.get("/health")
async def health():
    """健康检查"""
    logger.info("[router] health check")
    return {
        "status": "ok",
        "service": "cloud_drive",
        "server_threads": storage.SERVER_THREADS,
        "server_zstd_level": storage.SERVER_ZSTD_LEVEL,
        "client_zstd_level": storage.CLIENT_ZSTD_LEVEL,
    }


@router.post("/upload/{filename}")
async def upload_file(
    filename: str,
    request: Request,
    owner: str = Query("default", description="文件所有者"),
):
    """上传文件

    客户端流式发送 zstd-15 压缩后的字节流（建议 Content-Type: application/octet-stream）。
    服务端接收后：
      1. zstd -d -T128 解压客户端的 zstd-15 流
      2. zstd -22 --ultra -T128 重新压缩为存储格式
      3. 计算原始文件 SHA256
      4. 写入元数据

    由于请求体可能很大，使用 request.stream() 流式读取，避免一次性加载到内存。
    """
    t_start = time.time()
    logger.info(
        f"[router] upload 开始 filename={filename} owner={owner} "
        f"content_length={request.headers.get('content-length', 'unknown')}"
    )

    # 流式读取请求体（异步生成器）
    async def stream_body():
        async for chunk in request.stream():
            if chunk:
                yield chunk

    try:
        result = await storage.receive_upload(
            filename=filename,
            async_stream=stream_body(),
            owner=owner,
            total_size_hint=int(request.headers.get("content-length", 0)) or None,
        )
        logger.info(f"[router] upload 完成 filename={filename} 总用时={time.time() - t_start:.2f}s")
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"[router] upload 失败 filename={filename} err={e}")
        raise HTTPException(status_code=500, detail=f"上传失败: {e}")


@router.get("/list")
async def list_files(owner: Optional[str] = Query(None, description="按所有者过滤")):
    """列出所有文件"""
    files = await storage.list_files(owner=owner)
    return {"files": files, "count": len(files)}


@router.get("/download/{file_id}")
async def download_file(file_id: str, request: Request):
    """下载文件 - 直接流式传输服务端存储的 zstd-22 文件

    支持客户端用 HTTP Range 并行下载多个分片。

    客户端收到 .zst22 后用本地 zstd -d -T24 解压即可还原原始文件。
    """
    info = await storage.get_download_stream(file_id)
    if not info:
        raise HTTPException(status_code=404, detail="文件不存在")

    path: Path = info["path"]
    meta: dict = info["meta"]
    filename = meta.get("filename", f"{file_id}.bin")

    # 用 .zst22 扩展名让客户端知道这是 zstd-22 压缩文件
    download_name = f"{filename}.zst22"

    logger.info(
        f"[router] download id={file_id} filename={filename} "
        f"range={request.headers.get('range', 'none')}"
    )

    return FileResponse(
        path=str(path),
        media_type="application/octet-stream",
        filename=download_name,
        # FileResponse 自动支持 Range 请求
    )


@router.delete("/{file_id}")
async def delete_file(file_id: str):
    """删除文件"""
    ok = await storage.delete_file(file_id)
    if not ok:
        raise HTTPException(status_code=404, detail="文件不存在")
    return {"deleted": True, "id": file_id}


@router.patch("/{file_id}")
async def rename_file(file_id: str, req: RenameRequest):
    """重命名文件"""
    result = await storage.rename_file(file_id, req.new_filename)
    if not result:
        raise HTTPException(status_code=404, detail="文件不存在")
    return result


@router.post("/clear")
async def clear_cloud_drive(owner: Optional[str] = Query(None, description="按所有者过滤清空")):
    """清空网盘：删除所有文件（或指定 owner 的文件）以及服务端临时文件

    该操作不可恢复，请客户端在调用前要求用户二次确认。
    """
    logger.warning(f"[router] 清空网盘请求 owner={owner or 'all'}")
    try:
        result = await storage.clear_all_files(owner=owner)
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"[router] 清空网盘失败 err={e}")
        raise HTTPException(status_code=500, detail=f"清空失败: {e}")


@router.get("/quota")
async def get_quota(owner: Optional[str] = Query(None, description="按所有者过滤")):
    """获取配额/使用情况"""
    return await storage.get_quota(owner=owner)
