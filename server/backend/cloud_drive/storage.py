"""网盘服务端存储管理

负责：
- 物理文件存储路径管理（/root/cloud_drive/files/<id>.zst22）
- 元数据 JSON 持久化（/root/cloud_drive/metadata.json）
- 服务端 zstd-22 (--ultra) 重新压缩
- 服务端 zstd-15 流式解压（接收上传时）
- 全部使用 128 线程并行
"""
import json
import os
import shutil
import time
import uuid
import hashlib
import asyncio
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List

# 导入统一日志
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safety import get_logger

logger = get_logger("cloud_drive.storage")

# ============ 服务端存储配置 ============
# 服务端网盘根目录（绝对路径，部署在服务器上）
STORAGE_ROOT = Path("/root/cloud_drive")
FILES_DIR = STORAGE_ROOT / "files"          # 实际文件存储目录（.zst22）
META_FILE = STORAGE_ROOT / "metadata.json"  # 元数据 JSON
TEMP_DIR = STORAGE_ROOT / "tmp"             # 临时目录（解压/压缩中转）

# ============ zstd 参数 ============
# 客户端压缩等级（客户端用 15，服务端用 22 存储）
CLIENT_ZSTD_LEVEL = 15
# 服务端存储压缩等级（22 = 最大，需要 --ultra）
SERVER_ZSTD_LEVEL = 22
# 服务端线程数（128 线程并行）
SERVER_THREADS = 128


def _ensure_dirs():
    """确保存储目录存在"""
    FILES_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    if not META_FILE.exists():
        _save_metadata({})


def _load_metadata() -> Dict[str, Dict[str, Any]]:
    """加载元数据"""
    try:
        if META_FILE.exists():
            with open(META_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"[storage] 加载元数据失败: {e}")
    return {}


def _save_metadata(meta: Dict[str, Dict[str, Any]]):
    """保存元数据（原子写）"""
    try:
        tmp = META_FILE.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        os.replace(tmp, META_FILE)
    except Exception as e:
        logger.error(f"[storage] 保存元数据失败: {e}")
        raise


def _find_zstd() -> str:
    """查找 zstd 工具"""
    zstd = shutil.which("zstd")
    if not zstd:
        logger.error("[storage] zstd 工具未找到")
        raise RuntimeError("zstd 未安装")
    return zstd


# ============ 上传：流式接收 + 解压 + 重新压缩 ============

async def receive_upload(
    filename: str,
    async_stream,
    owner: str = "default",
    total_size_hint: Optional[int] = None,
    progress_callback=None,
) -> Dict[str, Any]:
    """接收客户端上传的 zstd-15 流，服务端解压后用 zstd-22 重新压缩存储

    流程：
      1. 异步接收客户端 zstd-15 压缩流 → 写入临时 .zst15 文件
      2. zstd -d -T128 解压 → 原始文件 tar/单个文件
      3. zstd -22 --ultra -T128 重新压缩 → <id>.zst22 存储文件
      4. 计算原始文件 SHA256 + 大小
      5. 写入元数据

    Args:
        filename: 原始文件名（客户端侧文件名，不含路径）
        async_stream: 异步字节流迭代器（async generator，每次 yield bytes）
        owner: 文件所有者
        total_size_hint: 上传总字节数（用于进度展示）
        progress_callback: 进度回调 fn(received_bytes, total_bytes)

    Returns:
        元数据字典
    """
    t_start = time.time()
    _ensure_dirs()
    zstd = _find_zstd()
    file_id = str(uuid.uuid4())[:12]

    logger.info(f"[upload] 开始接收 filename={filename} owner={owner} id={file_id}")

    # 临时文件路径
    tmp_zst15 = TEMP_DIR / f"{file_id}.zst15"
    tmp_raw = TEMP_DIR / f"{file_id}.raw"
    final_zst22 = FILES_DIR / f"{file_id}.zst22"

    received_bytes = 0
    try:
        # ---- 步骤 1: 异步接收 zstd-15 流到临时文件 ----
        logger.info(f"[upload] [1/4] 异步接收 zstd-15 流到临时文件 {tmp_zst15.name}")
        t0 = time.time()
        with open(tmp_zst15, "wb") as f:
            async for chunk in async_stream:
                if not chunk:
                    continue
                f.write(chunk)
                received_bytes += len(chunk)
                if progress_callback:
                    try:
                        progress_callback(received_bytes, total_size_hint or 0)
                    except Exception:
                        pass
        t_recv = time.time() - t0
        logger.info(
            f"[upload] [1/4] 接收完成 received={received_bytes / 1024 / 1024:.2f}MB "
            f"用时={t_recv:.2f}s 速度={received_bytes / 1024 / 1024 / max(t_recv, 0.01):.2f}MB/s"
        )

        # ---- 步骤 2: 服务端 zstd -d -T128 解压（在线程池中执行）----
        logger.info(f"[upload] [2/4] 服务端 zstd -d -T{SERVER_THREADS} 解压")
        t0 = time.time()
        proc = await asyncio.to_thread(
            _run_subprocess,
            [zstd, "-d", f"-T{SERVER_THREADS}", "-c", "-q", "-f", str(tmp_zst15)],
            capture_output=True,
            stdout_path=str(tmp_raw),
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", "ignore")[:500] if proc.stderr else ""
            logger.error(f"[upload] zstd 解压失败 rc={proc.returncode} err={err}")
            raise RuntimeError(f"服务端 zstd 解压失败: {err}")
        raw_size = tmp_raw.stat().st_size
        t_decompress = time.time() - t0
        logger.info(
            f"[upload] [2/4] 解压完成 raw_size={raw_size / 1024 / 1024:.2f}MB "
            f"用时={t_decompress:.2f}s 速度={raw_size / 1024 / 1024 / max(t_decompress, 0.01):.2f}MB/s"
        )

        # ---- 步骤 3: 计算原始文件 SHA256 ----
        logger.info(f"[upload] [3/4] 计算原始文件 SHA256")
        t0 = time.time()
        sha256, _ = await asyncio.to_thread(_sha256_file, str(tmp_raw))
        t_sha = time.time() - t0
        logger.info(f"[upload] [3/4] SHA256={sha256[:16]}... 用时={t_sha:.2f}s")

        # ---- 步骤 4: zstd -22 --ultra -T128 重新压缩 ----
        logger.info(
            f"[upload] [4/4] 服务端 zstd -{SERVER_ZSTD_LEVEL} --ultra -T{SERVER_THREADS} 重新压缩"
        )
        t0 = time.time()
        proc = await asyncio.to_thread(
            _run_subprocess,
            [zstd, f"-{SERVER_ZSTD_LEVEL}", "--ultra", f"-T{SERVER_THREADS}",
             "-c", "-q", "-f", str(tmp_raw)],
            capture_output=True,
            stdout_path=str(final_zst22),
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", "ignore")[:500] if proc.stderr else ""
            logger.error(f"[upload] zstd-22 压缩失败 rc={proc.returncode} err={err}")
            raise RuntimeError(f"服务端 zstd-22 压缩失败: {err}")
        compressed_size = final_zst22.stat().st_size
        t_compress = time.time() - t0
        ratio = compressed_size / raw_size if raw_size > 0 else 0
        logger.info(
            f"[upload] [4/4] zstd-22 压缩完成 compressed={compressed_size / 1024 / 1024:.2f}MB "
            f"用时={t_compress:.2f}s ratio={ratio:.4f} (1:{1 / ratio:.2f})"
            if ratio > 0 else
            f"[upload] [4/4] zstd-22 压缩完成 compressed={compressed_size / 1024 / 1024:.2f}MB"
        )

        # ---- 写入元数据 ----
        meta = _load_metadata()
        meta[file_id] = {
            "id": file_id,
            "filename": filename,
            "owner": owner,
            "raw_size": raw_size,
            "compressed_size": compressed_size,
            "received_zst15_size": received_bytes,
            "sha256": sha256,
            "upload_time": int(time.time()),
            "zstd_level": SERVER_ZSTD_LEVEL,
        }
        _save_metadata(meta)

        t_total = time.time() - t_start
        logger.info(
            f"[upload] 完成 id={file_id} filename={filename} 总用时={t_total:.2f}s "
            f"ratio={ratio:.4f}"
        )

        return {
            "id": file_id,
            "filename": filename,
            "raw_size": raw_size,
            "compressed_size": compressed_size,
            "sha256": sha256,
            "upload_time": meta[file_id]["upload_time"],
            "ratio": round(ratio, 4),
            "total_time_s": round(t_total, 3),
            "receive_time_s": round(t_recv, 3),
            "decompress_time_s": round(t_decompress, 3),
            "compress_time_s": round(t_compress, 3),
        }
    except Exception as e:
        logger.error(f"[upload] 失败 id={file_id} filename={filename} err={e}")
        # 清理失败的临时文件
        for p in [tmp_zst15, tmp_raw]:
            try:
                if p.exists():
                    p.unlink()
            except Exception:
                pass
        # 如果最终文件已生成但元数据写入失败，也清理
        if file_id not in _load_metadata() and final_zst22.exists():
            try:
                final_zst22.unlink()
            except Exception:
                pass
        raise
    finally:
        # 清理临时文件（保留 final_zst22）
        for p in [tmp_zst15, tmp_raw]:
            try:
                if p.exists():
                    p.unlink()
            except Exception:
                pass


# ============ 下载：流式传输 zstd-22 文件 ============

async def get_download_stream(file_id: str) -> Dict[str, Any]:
    """获取下载文件信息（直接流式传输 .zst22 文件给客户端）

    客户端收到 .zst22 后用本地 zstd -d -T24 解压即可。
    服务端不做任何额外压缩（已存储为 zstd-22，直接流式传输）。

    Returns:
        {"path": <zst22 file path>, "meta": <metadata dict>}
    """
    _ensure_dirs()
    meta = _load_metadata()
    if file_id not in meta:
        logger.warning(f"[download] 文件不存在 id={file_id}")
        return None
    info = meta[file_id]
    zst22_path = FILES_DIR / f"{file_id}.zst22"
    if not zst22_path.exists():
        logger.error(f"[download] 存储文件丢失 id={file_id} path={zst22_path}")
        return None
    logger.info(
        f"[download] 准备流式传输 id={file_id} filename={info.get('filename')} "
        f"size={zst22_path.stat().st_size / 1024 / 1024:.2f}MB"
    )
    return {"path": zst22_path, "meta": info}


# ============ 文件管理 ============

async def list_files(owner: Optional[str] = None) -> List[Dict[str, Any]]:
    """列出所有文件（可选按 owner 过滤）"""
    _ensure_dirs()
    meta = _load_metadata()
    files = list(meta.values())
    if owner:
        files = [f for f in files if f.get("owner") == owner]
    files.sort(key=lambda x: x.get("upload_time", 0), reverse=True)
    logger.info(f"[list] 列出 {len(files)} 个文件 owner={owner}")
    return files


async def delete_file(file_id: str) -> bool:
    """删除文件（物理 + 元数据）"""
    _ensure_dirs()
    meta = _load_metadata()
    if file_id not in meta:
        logger.warning(f"[delete] 文件不存在 id={file_id}")
        return False
    zst22_path = FILES_DIR / f"{file_id}.zst22"
    try:
        if zst22_path.exists():
            zst22_path.unlink()
    except Exception as e:
        logger.error(f"[delete] 物理删除失败 id={file_id} err={e}")
    info = meta.pop(file_id)
    _save_metadata(meta)
    logger.info(
        f"[delete] 删除完成 id={file_id} filename={info.get('filename')}"
    )
    return True


async def rename_file(file_id: str, new_filename: str) -> Optional[Dict[str, Any]]:
    """重命名文件（仅元数据，物理文件不变）"""
    _ensure_dirs()
    meta = _load_metadata()
    if file_id not in meta:
        logger.warning(f"[rename] 文件不存在 id={file_id}")
        return None
    old_name = meta[file_id]["filename"]
    meta[file_id]["filename"] = new_filename
    _save_metadata(meta)
    logger.info(f"[rename] id={file_id} '{old_name}' → '{new_filename}'")
    return meta[file_id]


async def get_quota(owner: Optional[str] = None) -> Dict[str, Any]:
    """获取配额/使用情况"""
    _ensure_dirs()
    meta = _load_metadata()
    files = list(meta.values())
    if owner:
        files = [f for f in files if f.get("owner") == owner]
    total_compressed = sum(f.get("compressed_size", 0) for f in files)
    total_raw = sum(f.get("raw_size", 0) for f in files)
    logger.info(
        f"[quota] owner={owner} count={len(files)} "
        f"raw={total_raw / 1024 / 1024:.2f}MB compressed={total_compressed / 1024 / 1024:.2f}MB"
    )
    return {
        "file_count": len(files),
        "total_raw_bytes": total_raw,
        "total_compressed_bytes": total_compressed,
        "compression_ratio": round(total_compressed / total_raw, 4) if total_raw > 0 else 0,
    }


async def clear_all_files(owner: Optional[str] = None) -> Dict[str, Any]:
    """清空网盘：删除所有文件（或指定 owner 的文件）、物理存储、元数据

    会保留 STORAGE_ROOT 目录结构，但清空 files/ 下的所有 .zst22 文件，
    并将 metadata.json 重置为空字典（或移除指定 owner 的条目）。
    """
    _ensure_dirs()
    meta = _load_metadata()
    deleted_ids: List[str] = []
    deleted_count = 0
    deleted_raw = 0
    deleted_compressed = 0

    # 确定要删除的文件 ID 列表
    ids_to_delete = []
    if owner:
        ids_to_delete = [fid for fid, info in meta.items() if info.get("owner") == owner]
    else:
        ids_to_delete = list(meta.keys())

    for fid in ids_to_delete:
        info = meta.pop(fid, None)
        if info is None:
            continue
        zst22_path = FILES_DIR / f"{fid}.zst22"
        try:
            if zst22_path.exists():
                size = zst22_path.stat().st_size
                zst22_path.unlink()
                deleted_compressed += size
        except Exception as e:
            logger.error(f"[clear] 删除物理文件失败 id={fid} err={e}")
            # 即使物理删除失败，也继续清理元数据
        deleted_ids.append(fid)
        deleted_count += 1
        deleted_raw += info.get("raw_size", 0)

    # 保存更新后的元数据
    _save_metadata(meta)

    # 清理空的/残留的临时目录内容（保留目录本身）
    try:
        if TEMP_DIR.exists():
            for p in TEMP_DIR.iterdir():
                try:
                    if p.is_file():
                        p.unlink()
                    elif p.is_dir():
                        shutil.rmtree(p)
                except Exception as e:
                    logger.warning(f"[clear] 清理临时文件失败 path={p} err={e}")
    except Exception as e:
        logger.error(f"[clear] 清理临时目录失败 err={e}")

    logger.info(
        f"[clear] 清空完成 owner={owner or 'all'} "
        f"deleted={deleted_count} raw={deleted_raw / 1024 / 1024:.2f}MB "
        f"compressed={deleted_compressed / 1024 / 1024:.2f}MB"
    )
    return {
        "cleared": True,
        "owner": owner,
        "deleted_count": deleted_count,
        "deleted_ids": deleted_ids,
        "deleted_raw_bytes": deleted_raw,
        "deleted_compressed_bytes": deleted_compressed,
    }


# ============ 内部工具 ============

def _run_subprocess(cmd: list, capture_output: bool = True,
                    stdout_path: Optional[str] = None) -> subprocess.CompletedProcess:
    """运行子进程，可选择将 stdout 写入文件"""
    if stdout_path:
        with open(stdout_path, "wb") as fout:
            # stdout 已重定向到文件，stderr 通过 PIPE 捕获
            return subprocess.run(cmd, stdout=fout, stderr=subprocess.PIPE)
    return subprocess.run(cmd, capture_output=capture_output)


def _sha256_file(path: str) -> tuple:
    """计算文件 SHA256"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest(), 0


# 启动时初始化
try:
    _ensure_dirs()
    logger.info(f"[storage] 初始化完成 root={STORAGE_ROOT}")
except Exception as e:
    logger.error(f"[storage] 初始化失败: {e}")
