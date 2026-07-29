"""CompreFace 人脸识别服务（原生 Python 替代 Docker 容器）

替代 exadel/compreface-api:1.2.0 镜像，使用 face_recognition 库进行人脸检测与识别。
端口：3300

端点：
    POST /api/v1/faces              添加人脸到 collection（支持 multipart 文件 / URL / base64）
    POST /api/v1/search            人脸搜索（主端点）
    POST /api/v1/recognition       人脸识别（兼容 compreface_client.py 客户端）
    POST /api/v1/detection/detect  人脸检测（兼容客户端）
    GET  /api/v1/faces             列出 collection 中的人脸
    GET  /health                   健康检查

face_recognition 库不可用时优雅降级，返回空结果 {"faces": [], "result": []}。
可独立运行：python3 compreface_mock.py
"""
import os
import io
import base64
import asyncio
import logging
import uuid
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, File, Form, Query, UploadFile
from pydantic import BaseModel

# ============================================
# 日志配置
# ============================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("compreface")

# ============================================
# 配置（环境变量可覆盖）
# ============================================
SERVICE_HOST = os.getenv("COMPREFACE_HOST", "XXX.XX.XX.XX")
SERVICE_PORT = int(os.getenv("COMPREFACE_PORT", "3300"))

app = FastAPI(title="CompreFace Mock Service", version="1.0.0")

# ============================================
# face_recognition 库懒加载（优雅降级）
# ============================================
_face_recognition = None
_fr_available: Optional[bool] = None


def _try_import_face_recognition():
    """尝试导入 face_recognition 库"""
    global _face_recognition, _fr_available
    if _fr_available is not None:
        return _face_recognition
    try:
        import face_recognition

        _face_recognition = face_recognition
        _fr_available = True
        logger.info("face_recognition 库可用，人脸检测/识别功能启用")
    except Exception:
        _face_recognition = None
        _fr_available = False
        logger.warning("face_recognition 库未安装，人脸功能降级为空结果")
    return _face_recognition


# ============================================
# 内存人脸存储（subject -> [encodings]，使 search 可返回结果）
# ============================================
_face_store: Dict[str, List[List[float]]] = {}


# ============================================
# 辅助方法：获取图片字节
# ============================================
async def _get_image_bytes(
    file: Optional[UploadFile],
    image_url: Optional[str],
    image_base64: Optional[str],
) -> Optional[bytes]:
    """从 multipart 文件 / URL / base64 获取图片字节"""
    if file is not None:
        return await file.read()
    if image_url:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            resp = await client.get(image_url)
            if resp.status_code != 200:
                logger.warning("图片下载失败: HTTP %s", resp.status_code)
                return None
            return resp.content
    if image_base64:
        return base64.b64decode(image_base64)
    return None


def _detect_faces_sync(img_bytes: bytes) -> List[Dict[str, Any]]:
    """同步检测人脸，返回 CompreFace 兼容格式的结果列表"""
    fr = _try_import_face_recognition()
    if fr is None:
        return []
    try:
        import numpy as np
        from PIL import Image

        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img_array = np.array(img)
        locations = fr.face_locations(img_array)
        encodings = fr.face_encodings(img_array, locations)

        results = []
        for i, (top, right, bottom, left) in enumerate(locations):
            results.append(
                {
                    "box": {
                        "top": int(top),
                        "left": int(left),
                        "width": int(right - left),
                        "height": int(bottom - top),
                        "probability": 0.95,
                    },
                    "det_prob": 0.95,
                    "encoding": encodings[i].tolist() if i < len(encodings) else [],
                    "gender": {"value": "unknown"},
                    "age": {"low": 0, "high": 0},
                    "landmarks": [],
                }
            )
        return results
    except Exception as e:
        logger.warning("人脸检测失败（降级为空结果）: %s", e)
        return []


def _recognize_sync(img_bytes: bytes, limit: int = 5, threshold: float = 0.6) -> List[Dict[str, Any]]:
    """同步识别已知人脸，返回匹配结果列表"""
    fr = _try_import_face_recognition()
    if fr is None or not _face_store:
        return []
    try:
        import numpy as np
        from PIL import Image

        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img_array = np.array(img)
        locations = fr.face_locations(img_array)
        encodings = fr.face_encodings(img_array, locations)
        if not encodings:
            return []

        results = []
        for i, encoding in enumerate(encodings):
            top, right, bottom, left = locations[i]
            subjects = []
            # 与存储中的每个人脸比对
            for subject, stored_encodings in _face_store.items():
                for stored in stored_encodings:
                    matches = fr.compare_faces([stored], encoding, tolerance=1 - threshold)
                    if any(matches):
                        distances = fr.face_distance([stored], encoding)
                        similarity = max(0.0, min(1.0, 1 - float(distances[0])))
                        subjects.append({"subject": subject, "similarity": similarity})
            # 按相似度降序，取前 limit 个
            subjects.sort(key=lambda x: x["similarity"], reverse=True)
            subjects = subjects[:limit]
            results.append(
                {
                    "box": {
                        "top": int(top),
                        "left": int(left),
                        "width": int(right - left),
                        "height": int(bottom - top),
                        "probability": 0.95,
                    },
                    "subjects": subjects,
                }
            )
        return results
    except Exception as e:
        logger.warning("人脸识别失败（降级为空结果）: %s", e)
        return []


def _add_face_sync(img_bytes: bytes, subject: str) -> Dict[str, Any]:
    """同步添加人脸到内存 collection"""
    fr = _try_import_face_recognition()
    if fr is None:
        return {"image_id": "", "subject": subject, "success": False}
    try:
        import numpy as np
        from PIL import Image

        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        img_array = np.array(img)
        encodings = fr.face_encodings(img_array)
        if not encodings:
            return {"image_id": "", "subject": subject, "success": False}
        image_id = str(uuid.uuid4())
        _face_store.setdefault(subject, []).append(encodings[0].tolist())
        return {"image_id": image_id, "subject": subject, "success": True}
    except Exception as e:
        logger.warning("添加人脸失败（降级）: %s", e)
        return {"image_id": "", "subject": subject, "success": False}


# ============================================
# JSON 请求模型（支持 URL/base64 方式）
# ============================================
class FaceJsonRequest(BaseModel):
    url: Optional[str] = None
    base64: Optional[str] = None
    image_base64: Optional[str] = None


class AddFaceJsonRequest(BaseModel):
    url: Optional[str] = None
    base64: Optional[str] = None
    image_base64: Optional[str] = None
    subject: str = ""


# ============================================
# API 端点
# ============================================
@app.post("/api/v1/faces")
async def add_face(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    image_base64: Optional[str] = Form(None),
    subject: str = Query(""),
):
    """添加人脸到 collection

    兼容客户端 multipart 上传（file 字段），也支持 image_url / image_base64 表单字段。
    返回 {"image_id": "...", "subject": "..."}
    """
    img_bytes = await _get_image_bytes(file, image_url, image_base64)
    if not img_bytes:
        return {"image_id": "", "subject": subject, "success": False}
    result = await asyncio.to_thread(_add_face_sync, img_bytes, subject or "")
    return result


@app.post("/api/v1/search")
async def search_faces(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    image_base64: Optional[str] = Form(None),
    limit: int = Query(5),
    det_prob_threshold: float = Query(0.8),
):
    """人脸搜索（主端点）

    返回 {"result": [...], "faces": []}
    face_recognition 不可用时返回空结果。
    """
    img_bytes = await _get_image_bytes(file, image_url, image_base64)
    if not img_bytes:
        return {"result": [], "faces": []}
    results = await asyncio.to_thread(_recognize_sync, img_bytes, limit, 0.6)
    return {"result": results, "faces": []}


@app.post("/api/v1/recognition")
async def recognize_faces(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    image_base64: Optional[str] = Form(None),
    limit: int = Query(5),
    det_prob_threshold: float = Query(0.8),
    face_plugins: str = Query(""),
):
    """人脸识别（兼容 compreface_client.py 客户端）

    客户端通过 multipart file + x-api-key 调用，此处接受相同字段。
    返回 {"result": [...]}
    """
    img_bytes = await _get_image_bytes(file, image_url, image_base64)
    if not img_bytes:
        return {"result": []}
    results = await asyncio.to_thread(_recognize_sync, img_bytes, limit, 0.6)
    return {"result": results}


@app.post("/api/v1/detection/detect")
async def detect_faces(
    file: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    image_base64: Optional[str] = Form(None),
    det_prob_threshold: float = Query(0.8),
):
    """人脸检测（兼容 compreface_client.py 客户端）

    返回 {"result": [{box, det_prob, gender, age, landmarks}, ...]}
    face_recognition 不可用时返回空结果。
    """
    img_bytes = await _get_image_bytes(file, image_url, image_base64)
    if not img_bytes:
        return {"result": []}
    results = await asyncio.to_thread(_detect_faces_sync, img_bytes)
    return {"result": results}


@app.get("/api/v1/faces")
async def list_faces():
    """列出 collection 中的所有人脸

    返回 {"faces": [...], "count": N}
    """
    faces = []
    for subject, encodings in _face_store.items():
        faces.append({"subject": subject, "count": len(encodings)})
    return {"faces": faces, "count": len(faces)}


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "ok",
        "service": "compreface",
        "face_recognition_available": _try_import_face_recognition() is not None,
        "stored_subjects": len(_face_store),
    }


@app.get("/")
async def root():
    """根路径信息"""
    return {
        "service": "CompreFace Mock",
        "endpoints": [
            "/api/v1/faces",
            "/api/v1/search",
            "/api/v1/recognition",
            "/api/v1/detection/detect",
            "/health",
        ],
    }


# ============================================
# 独立运行入口
# ============================================
if __name__ == "__main__":
    import uvicorn

    logger.info("启动 CompreFace Mock 服务: %s:%d", SERVICE_HOST, SERVICE_PORT)
    uvicorn.run(app, host=SERVICE_HOST, port=SERVICE_PORT, log_level="info")
