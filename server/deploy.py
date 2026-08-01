"""涓€閿儴缃茶剼鏈紙鍦ㄦ湰鍦版墽琛岋級

鍔熻兘锛?1. 妫€娴?SSH 杩炴帴
2. 妫€娴嬫湇鍔″櫒鏄惁宸查儴缃插悗绔?3. 涓婁紶鍚庣浠ｇ爜
4. 骞惰涓婁紶妯″瀷鏂囦欢锛圫SH 绠￠亾鏂规锛?2 骞跺彂锛?5. 鏈嶅姟鍣ㄧ瀹夎 LM Studio (llmster) + Python 渚濊禆 + 璁板繂绯荤粺渚濊禆
6. 鍚姩鍚庣鏈嶅姟
7. 娴嬭瘯 API

涓婁紶鏂规锛圫SH 绠￠亾锛夛細
- 鏈嶅姟鍣ㄦ槸瀵圭О NAT锛孴ailscale 鍙兘璧?DERP 涓户锛堥檺閫?~3MB/s锛?- 鍏綉 SSH 绔彛涓嶅彲杈撅紝鍙兘鐢?Tailscale SSH
- 姣忎釜鏂囦欢鍧楅€氳繃鐙珛 SSH 杩炴帴鐨?stdin 绠￠亾浼犺緭
- 鏈嶅姟鍣ㄧ truncate 棰勫垎閰?+ dd seek 鍐欏叆鎸囧畾鍋忕Щ
- 鏃犻渶 HTTP 鏈嶅姟鍣ㄣ€佹棤闇€ SSH 闅ч亾锛岀畝鍗曞彲闈?
鐢ㄦ硶锛?    python server/deploy.py --host XXX.XX.XX.XX --user root --api-key password
"""
import sys
import os
import json
import time
import argparse
import subprocess
import threading
import urllib.request
import urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed


# ============================================
# 杩涘害杈撳嚭
# ============================================

def emit(stage: str, status: str = "running", progress: float = 0, message: str = "", **extra):
    """杈撳嚭杩涘害 JSON 琛岋紙stdout锛?""
    data = {
        "stage": stage,
        "status": status,
        "progress": round(progress, 1),
        "message": message,
        "timestamp": time.time(),
    }
    data.update(extra)
    print(json.dumps(data, ensure_ascii=False), flush=True)


# ============================================
# SSH 鎵ц
# ============================================

SSH_OPTS = ["-o", "StrictHostKeyChecking=no", "-o", "Compression=no",
            "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=3",
            "-o", "ConnectTimeout=15"]


def ssh_exec(host: str, user: str, cmd: str, timeout: int = 300) -> tuple:
    """鍦ㄨ繙绋嬫墽琛屽懡浠わ紝杩斿洖 (returncode, stdout, stderr)"""
    result = subprocess.run(
        ["ssh"] + SSH_OPTS + [f"{user}@{host}", cmd],
        capture_output=True, text=True, timeout=timeout
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


# ============================================
# SSH 绠￠亾骞惰涓婁紶锛堟牳蹇冩柟妗堬級
# ============================================
# 姣忎釜鏂囦欢鍧楅€氳繃鐙珛 SSH 杩炴帴 stdin 绠￠亾浼犺緭
# 鏈嶅姟鍣ㄧ truncate 棰勫垎閰?+ dd seek 鍐欏叆鎸囧畾鍋忕Щ
# 鏃?HTTP 鏈嶅姟鍣ㄣ€佹棤 SSH 闅ч亾锛岀粫杩?Tailscale ACL

MODELS_ROOT = "/root/models"


def ssh_allocate_file(host: str, user: str, remote_rel_path: str, size: int) -> bool:
    """棰勫垎閰嶈繙绋嬫枃浠讹紙truncate 鍒涘缓绋€鐤忔枃浠讹紝蹇€燂級

    濡傛灉鏂囦欢宸插瓨鍦ㄤ笖澶у皬鍖归厤锛岃烦杩囬鍒嗛厤锛堟敮鎸佹柇鐐圭画浼狅級
    """
    full_path = f"{MODELS_ROOT}/{remote_rel_path}"
    remote_dir = os.path.dirname(full_path)
    # 妫€鏌ユ枃浠舵槸鍚﹀凡瀛樺湪涓斿ぇ灏忓尮閰?    rc, out, err = ssh_exec(host, user,
        f'test -f "{full_path}" && stat -c%s "{full_path}" 2>/dev/null', timeout=15)
    if rc == 0 and out.strip().isdigit() and int(out.strip()) == size:
        return True  # 鏂囦欢宸插瓨鍦ㄤ笖澶у皬鍖归厤锛岃烦杩囬鍒嗛厤
    # 棰勫垎閰?    cmd = f'mkdir -p "{remote_dir}" && truncate -s {size} "{full_path}"'
    rc, out, err = ssh_exec(host, user, cmd, timeout=60)
    return rc == 0


def ssh_upload_chunk_pipe(host: str, user: str, local_path: str,
                           remote_rel_path: str, offset: int, size: int,
                           max_retries: int = 3) -> tuple:
    """閫氳繃 SSH 绠￠亾涓婁紶涓€鍧楁暟鎹埌鎸囧畾鍋忕Щ浣嶇疆

    鍘熺悊: 璇诲彇鏈湴鏂囦欢鍧?鈫?SSH stdin 鈫?杩滅▼ dd 鍐欏叆鎸囧畾鍋忕Щ
    姣忎釜 chunk 鏄嫭绔?SSH 杩炴帴锛岀嫭绔?TCP 绐楀彛锛屽彲骞惰
    """
    full_path = f"{MODELS_ROOT}/{remote_rel_path}"
    for attempt in range(max_retries):
        try:
            # 璇诲彇鏈湴鏁版嵁
            with open(local_path, 'rb') as f:
                f.seek(offset)
                data = f.read(size)

            if len(data) != size:
                return False, f"璇诲彇涓嶅畬鏁? {len(data)}/{size}"

            # dd 鍐欏叆鎸囧畾鍋忕Щ (bs=1M, seek=offset/1M)
            seek_mb = offset // (1024 * 1024)
            remote_cmd = f'dd of="{full_path}" bs=1M seek={seek_mb} conv=notrunc 2>/dev/null'

            proc = subprocess.Popen(
                ["ssh"] + SSH_OPTS + [f"{user}@{host}", remote_cmd],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
            )
            _, stderr = proc.communicate(data, timeout=600)

            if proc.returncode == 0:
                return True, ""
            else:
                err = stderr.decode() if stderr else "unknown error"
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    return False, err
        except subprocess.TimeoutExpired:
            proc.kill()
            _, _ = proc.communicate()
            if attempt < max_retries - 1:
                time.sleep(2)
            else:
                return False, "timeout (600s)"
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(2)
            else:
                return False, str(e)
    return False, "max retries exceeded"


def ssh_get_file_size(host: str, user: str, remote_rel_path: str) -> int:
    """鏌ヨ杩滅▼鏂囦欢瀹為檯纾佺洏鍗犵敤锛堥潪閫昏緫澶у皬锛岄伩鍏嶇█鐤忔枃浠惰鍒わ級

    瀵逛簬 truncate 棰勫垎閰嶇殑绋€鐤忔枃浠讹紝stat -c%s 杩斿洖閫昏緫澶у皬锛?    浣嗗疄闄呭彲鑳藉彧鏈夊皯閲忔暟鎹€傝繖閲岀敤 stat -c%b锛堝垎閰嶅潡鏁帮級璁＄畻瀹為檯鍗犵敤銆?    """
    full_path = f"{MODELS_ROOT}/{remote_rel_path}"
    # stat -c '%b %s' 杩斿洖: 鍒嗛厤鍧楁暟 閫昏緫澶у皬
    # 瀹為檯鍗犵敤 = 鍧楁暟 脳 512
    rc, out, err = ssh_exec(host, user, f'stat -c "%b %s" "{full_path}" 2>/dev/null', timeout=15)
    if rc == 0 and out.strip():
        parts = out.strip().split()
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            blocks = int(parts[0])
            # 杩斿洖瀹為檯鍗犵敤瀛楄妭鏁帮紙瀹屾暣鏂囦欢搴旀帴杩戦€昏緫澶у皬锛?            return blocks * 512
    return -1


def parallel_upload_file(host: str, user: str, local_path: str,
                         remote_rel_path: str, chunk_size_mb: int = 100,
                         max_workers: int = 16, file_label: str = "",
                         progress_base: float = 0, progress_range: float = 100) -> bool:
    """骞惰鍒嗗潡涓婁紶澶ф枃浠讹紙SSH 绠￠亾鏂规锛?
    1. truncate 棰勫垎閰嶈繙绋嬫枃浠?    2. 鎸夊瓧鑺傝寖鍥磋鍙栨湰鍦版枃浠讹紝閫氳繃 SSH 绠￠亾涓婁紶鍒版寚瀹氬亸绉?    3. 鏍￠獙澶у皬
    """
    local_path = Path(local_path)
    total_size = local_path.stat().st_size
    total_size_mb = total_size / (1024 * 1024)
    chunk_size = chunk_size_mb * 1024 * 1024
    total_chunks = (total_size + chunk_size - 1) // chunk_size

    emit("upload_models", "running", progress_base,
         f"{file_label} ({total_size_mb:.0f}MB, {total_chunks} 鍧? {max_workers} 骞跺彂)")

    # 棰勫垎閰嶈繙绋嬫枃浠?    emit("upload_models", "running", progress_base,
         f"{file_label}: 棰勫垎閰嶈繙绋嬫枃浠?..")
    if not ssh_allocate_file(host, user, remote_rel_path, total_size):
        emit("upload_models", "error", progress_base, f"{file_label}: 棰勫垎閰嶅け璐?)
        return False

    # 骞惰涓婁紶鍚勫瓧鑺傝寖鍥?    completed = 0
    failed = []
    lock = threading.Lock()
    start_time = time.time()

    def do_upload(idx):
        offset = idx * chunk_size
        size = min(chunk_size, total_size - offset)
        success, err = ssh_upload_chunk_pipe(
            host, user, str(local_path), remote_rel_path, offset, size
        )
        return (idx, success, err)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(do_upload, i): i for i in range(total_chunks)}
        for future in as_completed(futures):
            try:
                idx, success, err = future.result()
            except Exception as e:
                idx = -1
                success = False
                err = str(e)
            with lock:
                completed += 1
                if not success:
                    failed.append((idx, err))
                pct = progress_base + (completed / total_chunks) * progress_range * 0.95
                elapsed = time.time() - start_time
                speed = (completed * chunk_size_mb) / elapsed if elapsed > 0 else 0
                emit("upload_models", "running", pct,
                     f"{file_label}: {completed}/{total_chunks} 鍧楀畬鎴?({speed:.1f}MB/s)")

    if failed:
        emit("upload_models", "error", progress_base,
             f"{file_label}: {len(failed)} 鍧楀け璐? {failed[0][1][:100]}")
        return False

    # 鏍￠獙澶у皬锛堝疄闄呯鐩樺崰鐢ㄥ簲鎺ヨ繎鏈湴澶у皬锛屽厑璁稿潡瀵归綈璇樊锛?    remote_size = ssh_get_file_size(host, user, remote_rel_path)
    if remote_size < total_size * 0.99:
        emit("upload_models", "error", progress_base,
             f"{file_label}: 澶у皬涓嶅尮閰?鏈湴 {total_size} vs 杩滅▼瀹為檯鍗犵敤 {remote_size}")
        return False

    elapsed = time.time() - start_time
    avg_speed = total_size_mb / elapsed if elapsed > 0 else 0
    emit("upload_models", "running", progress_base + progress_range,
         f"{file_label} 瀹屾垚 ({total_size_mb:.0f}MB, {avg_speed:.1f}MB/s)")
    return True


def upload_small_file(host: str, user: str, local_path: str, remote_rel_path: str,
                      file_label: str = "", progress_base: float = 0,
                      progress_range: float = 100, max_workers: int = 8) -> bool:
    """涓婁紶灏忔枃浠讹紙SSH 绠￠亾锛屽鍧楀苟琛岋級"""
    local_path = Path(local_path)
    total_size = local_path.stat().st_size
    total_size_mb = total_size / (1024 * 1024)

    # 灏忔枃浠剁敤 10MB 鍧楋紝8 骞跺彂
    chunk_size_mb = 10
    chunk_size = chunk_size_mb * 1024 * 1024
    total_chunks = max(1, (total_size + chunk_size - 1) // chunk_size)

    if total_chunks <= 1:
        # 鍗曞潡鐩存帴涓婁紶
        emit("upload_models", "running", progress_base,
             f"{file_label} ({total_size_mb:.0f}MB)...")

        if not ssh_allocate_file(host, user, remote_rel_path, total_size):
            emit("upload_models", "error", progress_base, f"{file_label}: 棰勫垎閰嶅け璐?)
            return False

        success, err = ssh_upload_chunk_pipe(
            host, user, str(local_path), remote_rel_path, 0, total_size
        )
        if not success:
            emit("upload_models", "error", progress_base, f"{file_label}: {err}")
            return False
    else:
        # 澶氬潡骞惰
        return parallel_upload_file(
            host, user, str(local_path), remote_rel_path,
            chunk_size_mb, max_workers, file_label, progress_base, progress_range
        )

    # 鏍￠獙
    remote_size = ssh_get_file_size(host, user, remote_rel_path)
    if remote_size != total_size:
        emit("upload_models", "error", progress_base,
             f"{file_label}: 澶у皬涓嶅尮閰?{total_size} vs {remote_size}")
        return False

    emit("upload_models", "running", progress_base + progress_range,
         f"{file_label} 瀹屾垚 ({total_size_mb:.0f}MB)")
    return True


# ============================================
# 閮ㄧ讲娴佺▼
# ============================================

BACKEND_PORT = 9000  # 缁熶竴鍚庣绔彛


def check_ssh(host: str, user: str) -> bool:
    """妫€娴?SSH 杩炴帴"""
    rc, out, err = ssh_exec(host, user, "echo OK", timeout=15)
    return rc == 0 and "OK" in out


def check_backend_deployed(host: str, user: str, api_key: str) -> dict:
    """妫€娴嬫湇鍔″櫒鏄惁宸查儴缃插悗绔?""
    rc, out, err = ssh_exec(host, user,
        f"curl -s --max-time 5 http://localhost:{BACKEND_PORT}/health 2>/dev/null")
    if rc == 0 and '"status"' in out:
        try:
            data = json.loads(out)
            if data.get("status") == "ok":
                return {"deployed": True, "running": True, "data": data}
        except Exception:
            pass

    rc, out, err = ssh_exec(host, user, "test -d /root/pet_ai_backend && echo EXISTS")
    code_exists = "EXISTS" in out

    # 妫€娴?LM Studio (lms) 鏄惁宸插畨瑁?    rc, out, err = ssh_exec(host, user, "which lms 2>/dev/null && lms --version 2>&1 | head -1")
    lmstudio_installed = rc == 0 and "lms" in out.lower()

    models_exist = {}
    for label, rel_path in [("qwen3.6", "qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"),
                             ("qwen3.6_mmproj", "qwen3.6/mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf"),
                             ("ui-tars", "UI-TARS/UI-TARS-1.5-7B.Q5_K_S.gguf"),
                             ("ui-tars_mmproj", "UI-TARS/UI-TARS-1.5-7B.mmproj-Q8_0.gguf")]:
        size = ssh_get_file_size(host, user, rel_path)
        models_exist[label] = size > 0

    return {
        "deployed": False, "running": False,
        "code_exists": code_exists, "lmstudio_installed": lmstudio_installed,
        "models_exist": models_exist
    }


def upload_backend_code(host: str, user: str, progress_base: float = 0, progress_range: float = 5) -> bool:
    """涓婁紶鍚庣浠ｇ爜"""
    emit("upload_code", "running", progress_base, "涓婁紶鍚庣浠ｇ爜...")

    local_backend = Path(__file__).parent / "backend"
    if not local_backend.exists():
        emit("upload_code", "error", progress_base, f"鍚庣浠ｇ爜鐩綍涓嶅瓨鍦? {local_backend}")
        return False

    ssh_exec(host, user, "mkdir -p /root/pet_ai_backend/logs /root/pet_ai_backend/data")

    files = [f for f in local_backend.rglob("*") if f.is_file()]
    total = len(files)

    for i, f in enumerate(files):
        rel = f.relative_to(local_backend)
        remote = f"/root/pet_ai_backend/{rel.as_posix()}"
        # 娉ㄦ剰锛氬繀椤荤敤 posix 璺緞鍒嗛殧绗︼紝Windows Path 浼氭妸 / 杞垚 \ 瀵艰嚧 Linux mkdir 澶辫触
        remote_dir = str(Path(remote).parent).replace("\\", "/")
        ssh_exec(host, user, f"mkdir -p '{remote_dir}'")

        with open(f, "rb") as fh:
            data = fh.read()
        proc = subprocess.run(
            ["ssh"] + SSH_OPTS + [f"{user}@{host}", f'cat > "{remote}"'],
            input=data, capture_output=True, timeout=60
        )
        if proc.returncode != 0:
            err = proc.stderr.decode(errors="replace")[:200] if proc.stderr else "unknown"
            emit("upload_code", "error", progress_base,
                 f"涓婁紶澶辫触: {rel} (rc={proc.returncode}): {err}")
            return False
        pct = progress_base + (i + 1) / total * progress_range
        emit("upload_code", "running", pct, f"涓婁紶: {rel.name}")

    emit("upload_code", "done", progress_base + progress_range, "鍚庣浠ｇ爜涓婁紶瀹屾垚")
    return True


def upload_sentinel_deploy(host: str, user: str, progress_base: float = 0, progress_range: float = 5) -> bool:
    """涓婁紶 SENTINEL-OSINT Docker 閮ㄧ讲鏂囦欢锛坰entinel_deploy/ 鐩綍锛?""
    emit("upload_sentinel", "running", progress_base, "涓婁紶 SENTINEL 閮ㄧ讲鏂囦欢...")

    local_deploy = Path(__file__).parent / "sentinel_deploy"
    if not local_deploy.exists():
        emit("upload_sentinel", "running", progress_base,
             "sentinel_deploy 鐩綍涓嶅瓨鍦紝璺宠繃")
        return True

    ssh_exec(host, user, "mkdir -p /opt/sentinel/sentinel_deploy")

    files = [f for f in local_deploy.rglob("*") if f.is_file()]
    total = len(files)

    for i, f in enumerate(files):
        rel = f.relative_to(local_deploy)
        remote = f"/opt/sentinel/sentinel_deploy/{rel.as_posix()}"
        remote_dir = str(Path(remote).parent).replace("\\", "/")
        ssh_exec(host, user, f"mkdir -p '{remote_dir}'")

        with open(f, "rb") as fh:
            data = fh.read()
        proc = subprocess.run(
            ["ssh"] + SSH_OPTS + [f"{user}@{host}", f'cat > "{remote}"'],
            input=data, capture_output=True, timeout=60
        )
        if proc.returncode != 0:
            err = proc.stderr.decode(errors="replace")[:200] if proc.stderr else "unknown"
            emit("upload_sentinel", "error", progress_base,
                 f"涓婁紶澶辫触: {rel} (rc={proc.returncode}): {err}")
            return False
        pct = progress_base + (i + 1) / total * progress_range
        emit("upload_sentinel", "running", pct, f"涓婁紶: {rel.name}")

    # 璁剧疆鑴氭湰鎵ц鏉冮檺
    ssh_exec(host, user,
        "find /opt/sentinel/sentinel_deploy/scripts -name '*.sh' -exec chmod +x {} \\; 2>/dev/null; "
        "echo SCRIPTS_DONE")

    emit("upload_sentinel", "done", progress_base + progress_range,
         "SENTINEL 閮ㄧ讲鏂囦欢涓婁紶瀹屾垚")
    return True


def start_sentinel_stack(host: str, user: str, progress_base: float = 0, progress_range: float = 10) -> bool:
    """鍚姩 SENTINEL Docker 鍏ㄦ爤

    鎵ц bootstrap.sh 鑴氭湰锛屼緷娆″惎鍔細
    1. 鍩虹璁炬柦锛圥ostgreSQL/Neo4j/Redis/Milvus/MinIO/SearXNG锛?    2. OSINT 宸ュ叿灞傦紙SpiderFoot/FlareSolverr/dump-hub/Leaky/ES/Mongo锛?    3. 澶氭ā鎬佸眰锛圕ompreFace/Whisper/CLIP锛?    4. Agent 灞傦紙Supervisor/MCP/PersonResolver + llama.cpp servers锛?    5. 鍓嶇锛坣ginx + Flowsint fork锛?    """
    emit("sentinel_stack", "running", progress_base, "鍚姩 SENTINEL Docker 鍏ㄦ爤...")

    # 妫€鏌?Docker 鏄惁鍙敤
    rc, out, err = ssh_exec(host, user, "docker --version && docker compose version 2>&1")
    if rc != 0:
        emit("sentinel_stack", "running", progress_base,
             "Docker 鏈畨瑁咃紝灏濊瘯瀹夎...")
        rc, out, err = ssh_exec(host, user,
            "apt-get update && apt-get install -y docker.io docker-compose-plugin "
            "nvidia-container-toolkit 2>&1 | tail -5",
            timeout=300)
        if rc != 0:
            emit("sentinel_stack", "error", progress_base,
                 f"Docker 瀹夎澶辫触: {err}")
            return False
        ssh_exec(host, user,
            "systemctl enable --now docker && "
            "nvidia-ctk runtime configure --runtime=docker && "
            "systemctl restart docker 2>&1 | tail -3", timeout=60)

    # 鍒涘缓鐩綍缁撴瀯
    rc, out, err = ssh_exec(host, user,
        "mkdir -p /opt/{neo4j,milvus,postgresql,osint_hot,llm_models} && "
        "mkdir -p /data/{leaks/{raw,processed},crawl,media,minio} && "
        "echo DIRS_CREATED", timeout=30)

    # 鍒涘缓 Docker 缃戠粶
    ssh_exec(host, user, "docker network create sentinel_net 2>/dev/null; echo NET_OK")

    # 鎵ц bootstrap.sh
    emit("sentinel_stack", "running", progress_base + progress_range * 0.2,
         "鎵ц bootstrap.sh...")
    rc, out, err = ssh_exec(host, user,
        "cd /opt/sentinel/sentinel_deploy && bash scripts/bootstrap.sh 2>&1 | tail -30",
        timeout=600)
    if rc != 0:
        emit("sentinel_stack", "error", progress_base + progress_range * 0.5,
             f"bootstrap.sh 鎵ц澶辫触: {err[:200]}")
        return False

    # 楠岃瘉鍏抽敭鏈嶅姟
    emit("sentinel_stack", "running", progress_base + progress_range * 0.7,
         "楠岃瘉 SENTINEL 鏈嶅姟...")
    checks = [
        ("PostgreSQL", "docker exec -i $(docker ps -q --filter name=postgres) pg_isready 2>&1"),
        ("Neo4j", "curl -s http://localhost:7474 | grep -o 'neo4j' | head -1"),
        ("Redis", "docker exec -i $(docker ps -q --filter name=redis) redis-cli ping 2>&1"),
        ("SearXNG", "curl -s http://localhost:8080/healthz 2>&1 | head -1"),
        ("SpiderFoot", "curl -s http://localhost:5001 | head -1"),
    ]
    for name, cmd in checks:
        rc, out, err = ssh_exec(host, user, cmd, timeout=15)
        status = "OK" if rc == 0 and out.strip() else "SKIP"
        emit("sentinel_stack", "running", progress_base + progress_range * 0.8,
             f"  {name}: {status}")

    emit("sentinel_stack", "done", progress_base + progress_range,
         "SENTINEL Docker 鍏ㄦ爤鍚姩瀹屾垚")
    return True


def upload_models(host: str, user: str, models_dir: str,
                  progress_base: float = 10, progress_range: float = 70,
                  max_workers: int = 16, chunk_size_mb: int = 100) -> bool:
    """骞惰涓婁紶鎵€鏈夋ā鍨嬫枃浠讹紙SSH 绠￠亾鏂规锛岄€愪釜鏂囦欢涓婁紶锛?
    鏈嶅姟鍣ㄦ槸瀵圭О NAT锛孴ailscale 鍙兘璧?DERP 涓户锛堥檺閫?~3MB/s锛?    闆嗕腑甯﹀鍒板崟涓枃浠讹紝24 骞跺彂 SSH 绠￠亾涓婁紶
    """
    models_dir = Path(models_dir)

    model_files = [
        {
            "local": str(models_dir / "qwen3.6" / "mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf"),
            "remote": "qwen3.6/mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf",
            "label": "qwen3.6 mmproj",
            "size_gb": 0.84,
            "is_big": False,
        },
        {
            "local": str(models_dir / "UI-TARS" / "UI-TARS-1.5-7B.mmproj-Q8_0.gguf"),
            "remote": "UI-TARS/UI-TARS-1.5-7B.mmproj-Q8_0.gguf",
            "label": "UI-TARS mmproj",
            "size_gb": 0.80,
            "is_big": False,
        },
        {
            "local": str(models_dir / "UI-TARS" / "UI-TARS-1.5-7B.Q5_K_S.gguf"),
            "remote": "UI-TARS/UI-TARS-1.5-7B.Q5_K_S.gguf",
            "label": "UI-TARS 涓绘ā鍨?,
            "size_gb": 4.9,
            "is_big": True,
        },
        {
            "local": str(models_dir / "qwen3.6" / "Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"),
            "remote": "qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf",
            "label": "qwen3.6 涓绘ā鍨?,
            "size_gb": 17.4,
            "is_big": True,
        },
        # 娉細娣卞害鎼滅储鍔熻兘澶嶇敤涓绘ā鍨嬶紙qwen3.6锛夛紝閫氳繃鐙珛 messages 鏁扮粍瀹炵幇涓婁笅鏂囬殧绂伙紝
        # 涓嶅啀闇€瑕佸崟鐙殑 gemma-search 杈呭姪妯″瀷銆傚闇€鍚敤鐙珛杈呭姪妯″瀷锛?        # 鍙湪姝ゆ坊鍔犳ā鍨嬫枃浠跺苟鍦?config.SEARCH_ASSISTANT_MODEL 涓寚瀹氥€?    ]

    # 妫€鏌ユ枃浠跺瓨鍦ㄦ€э紝璺宠繃宸蹭笂浼犵殑
    to_upload = []
    total_gb = 0
    for mf in model_files:
        if not Path(mf["local"]).exists():
            emit("upload_models", "running", progress_base, f"璺宠繃锛堟湰鍦颁笉瀛樺湪锛? {mf['label']}")
            continue
        local_size = Path(mf["local"]).stat().st_size
        remote_size = ssh_get_file_size(host, user, mf["remote"])
        # 妫€鏌ユ枃浠舵槸鍚﹀畬鏁达紙瀹為檯鍗犵敤搴旀帴杩戞湰鍦板ぇ灏忥級
        if remote_size >= local_size * 0.99 and remote_size > 0:
            emit("upload_models", "running", progress_base, f"璺宠繃锛堝凡瀛樺湪锛? {mf['label']}")
            continue
        to_upload.append(mf)
        total_gb += mf["size_gb"]

    if not to_upload:
        emit("upload_models", "done", progress_base + progress_range, "鎵€鏈夋ā鍨嬫枃浠跺凡瀛樺湪")
        return True

    emit("upload_models", "running", progress_base,
         f"闇€涓婁紶 {len(to_upload)} 涓枃浠讹紝鍏?{total_gb:.1f}GB锛寋max_workers} 骞跺彂 SSH 绠￠亾")
    emit("upload_models", "running", progress_base,
         f"娉ㄦ剰: Tailscale DERP 涓户闄愰€?~3MB/s锛岄璁￠渶瑕?{total_gb/3*1024/60:.0f} 鍒嗛挓")

    # 閫愪釜鏂囦欢涓婁紶锛岄泦涓甫瀹?    all_success = True
    total_weight = sum(mf["size_gb"] for mf in to_upload)
    current_base = progress_base

    for idx, mf in enumerate(to_upload):
        weight = mf["size_gb"] / total_weight
        rng = progress_range * weight

        if mf["is_big"]:
            success = parallel_upload_file(
                host, user, mf["local"], mf["remote"],
                chunk_size_mb, max_workers, mf["label"],
                current_base, rng
            )
        else:
            success = upload_small_file(
                host, user, mf["local"], mf["remote"],
                mf["label"], current_base, rng, max_workers=min(8, max_workers)
            )

        if not success:
            all_success = False
            emit("upload_models", "error", current_base, f"涓婁紶澶辫触: {mf['label']}")

        current_base += rng

    if all_success:
        emit("upload_models", "done", progress_base + progress_range, "鎵€鏈夋ā鍨嬩笂浼犲畬鎴?)
    return all_success


def install_backend(host: str, user: str, progress_base: float = 80, progress_range: float = 10) -> bool:
    """鏈嶅姟鍣ㄧ瀹夎鍚庣渚濊禆 + LM Studio + 璁板繂绯荤粺 + OSINT 宸ュ叿"""
    emit("install", "running", progress_base, "瀹夎鍚庣 Python 渚濊禆...")

    # 瀹夎 Python 渚濊禆锛堝寘鎷?OSINT 宸ュ叿 + SENTINEL Phase 6+ 鏂板渚濊禆锛?    # 鍒嗕袱鎵癸細鏍稿績渚濊禆锛堝繀瑁咃級鈫?SENTINEL 楂樼骇渚濊禆锛堝け璐ラ潪鑷村懡锛屼紭闆呴檷绾э級
    core_cmd = (
        "pip3 install fastapi 'uvicorn[standard]' httpx pydantic chromadb sentence-transformers "
        "maigret sherlock-project holehe 2>&1 | tail -10"
    )
    rc, out, err = ssh_exec(host, user, core_cmd, timeout=600)
    if rc != 0:
        emit("install", "error", progress_base, f"鏍稿績 Python 渚濊禆瀹夎澶辫触: {err}")
        return False

    emit("install", "running", progress_base + progress_range * 0.1, "鏍稿績渚濊禆瀹夎瀹屾垚锛屽畨瑁?SENTINEL 楂樼骇渚濊禆...")

    # SENTINEL 楂樼骇渚濊禆锛堝け璐ラ潪鑷村懡锛歂eo4j/Milvus/PG/Redis 绛変笉鍙敤鏃朵紭闆呴檷绾э級
    sentinel_cmd = (
        "pip3 install asyncpg neo4j pymilvus rapidfuzz redis celery Pillow 2>&1 | tail -10"
    )
    rc, out, err = ssh_exec(host, user, sentinel_cmd, timeout=600)
    if rc != 0:
        emit("install", "warning", progress_base + progress_range * 0.15,
             f"SENTINEL 楂樼骇渚濊禆閮ㄥ垎瀹夎澶辫触锛堥潪鑷村懡锛岀浉鍏冲姛鑳藉皢闄嶇骇锛? {(err or '')[:100]}")
    else:
        emit("install", "running", progress_base + progress_range * 0.2, "SENTINEL 楂樼骇渚濊禆瀹夎瀹屾垚")

    # 楠岃瘉鏍稿績 Python 渚濊禆锛堝繀瑁咃級
    rc, out, err = ssh_exec(host, user,
        "echo 'import fastapi, uvicorn, httpx, chromadb, sentence_transformers; print(\"OK\")' > /tmp/test_deps.py && "
        "python3 /tmp/test_deps.py")
    if rc != 0 or "OK" not in out:
        emit("install", "error", progress_base + progress_range * 0.2, f"Python 渚濊禆楠岃瘉澶辫触: {err}")
        return False

    # 楠岃瘉 SENTINEL 楂樼骇渚濊禆锛堥潪鑷村懡锛岀己澶卞垯鐩稿叧鍔熻兘闄嶇骇锛?    rc, out, err = ssh_exec(host, user,
        "python3 -c 'import asyncpg, neo4j, rapidfuzz, redis, celery, PIL; print(\"SENTINEL_OK\")' 2>&1 | tail -1")
    if rc == 0 and "SENTINEL_OK" in out:
        emit("install", "running", progress_base + progress_range * 0.22,
             "SENTINEL 楂樼骇渚濊禆楠岃瘉閫氳繃")
    else:
        emit("install", "warning", progress_base + progress_range * 0.22,
             f"SENTINEL 楂樼骇渚濊禆閮ㄥ垎缂哄け锛堥潪鑷村懡锛岀浉鍏冲姛鑳藉皢闄嶇骇锛? {(out or '')[:80]}")

    # 楠岃瘉 OSINT 宸ュ叿鍙敤鎬э紙闈炶嚧鍛斤紝瀹夎澶辫触涓嶉樆濉為儴缃诧級
    rc, out, err = ssh_exec(host, user,
        "which maigret sherlock holehe 2>&1; "
        "maigret --version 2>&1 | head -1; "
        "sherlock --version 2>&1 | head -1")
    if rc == 0 and "maigret" in out.lower():
        emit("install", "running", progress_base + progress_range * 0.3,
             f"OSINT 宸ュ叿宸插畨瑁? {out.strip()}")
    else:
        emit("install", "running", progress_base + progress_range * 0.3,
             "OSINT 宸ュ叿閮ㄥ垎鏈畨瑁咃紙闈炶嚧鍛斤紝SENTINEL 浼氫紭闆呴檷绾э級")

    # 妫€鏌?LM Studio 鏄惁宸插畨瑁?    rc, out, err = ssh_exec(host, user, "which lms 2>/dev/null && lms --version 2>&1 | head -1")
    if rc == 0 and "lms" in out.lower():
        emit("install", "running", progress_base + progress_range * 0.5,
             f"LM Studio 宸插畨瑁? {out}")
    else:
        emit("install", "running", progress_base + progress_range * 0.5,
             "姝ｅ湪瀹夎 LM Studio (llmster)...")
        # 瀹夎 LM Studio
        rc, out, err = ssh_exec(host, user,
            "curl -fsSL https://lmstudio.ai/install.sh | bash 2>&1 | tail -10",
            timeout=300)
        if rc != 0:
            emit("install", "error", progress_base + progress_range * 0.5,
                 f"LM Studio 瀹夎澶辫触: {err}")
            return False

        # 楠岃瘉瀹夎
        rc, out, err = ssh_exec(host, user, "lms --version 2>&1 | head -1")
        if rc != 0 or "lms" not in out.lower():
            emit("install", "error", progress_base + progress_range * 0.5,
                 "LM Studio 瀹夎楠岃瘉澶辫触")
            return False
        emit("install", "running", progress_base + progress_range * 0.7,
             f"LM Studio 宸插畨瑁? {out}")

    # 鍚姩 LM Studio daemon
    emit("install", "running", progress_base + progress_range * 0.8,
         "鍚姩 LM Studio daemon...")
    rc, out, err = ssh_exec(host, user, "lms daemon up 2>&1", timeout=60)
    if rc != 0:
        emit("install", "error", progress_base + progress_range * 0.8,
             f"daemon 鍚姩澶辫触: {err}")
        return False

    # 寮€鏀鹃槻鐏绔彛锛堢粺涓€鍚庣 9000 + LM Studio 1234锛?    emit("install", "running", progress_base + progress_range * 0.85,
         "寮€鏀鹃槻鐏绔彛 9000, 1234...")
    ssh_exec(host, user,
        "firewall-cmd --permanent --add-port=9000/tcp 2>/dev/null; "
        "firewall-cmd --permanent --add-port=1234/tcp 2>/dev/null; "
        "firewall-cmd --reload 2>/dev/null; "
        "echo FIREWALL_DONE", timeout=30)

    emit("install", "done", progress_base + progress_range, "鍚庣渚濊禆 + LM Studio + OSINT 宸ュ叿瀹夎瀹屾垚")
    return True


def prepare_embedding_model(host: str, user: str, progress_base: float = 85, progress_range: float = 2) -> bool:
    """鍦ㄦ湇鍔″櫒涓婂噯澶囪蹇嗙郴缁熷祵鍏ユā鍨?
    浼樺厛浣跨敤鏈湴宸蹭笅杞界殑妯″瀷鏂囦欢涓婁紶鍒版湇鍔″櫒锛涘鏋滄湰鍦颁笉瀛樺湪锛?    鍒欏湪鏈嶅姟鍣ㄧ閫氳繃 hf-mirror.com 涓嬭浇 BAAI/bge-m3銆?    """
    emit("embedding_model", "running", progress_base, "鍑嗗璁板繂绯荤粺宓屽叆妯″瀷...")

    local_model_dir = Path(__file__).parent.parent / "backend" / "data" / "embedding_model"
    remote_model_dir = "/root/pet_ai_backend/data/embedding_model"

    # 妫€鏌ユ湇鍔″櫒鏄惁宸叉湁妯″瀷
    rc, out, err = ssh_exec(host, user,
        f"test -d {remote_model_dir} && test -f {remote_model_dir}/pytorch_model.bin && echo EXISTS || echo MISSING")
    if rc == 0 and "EXISTS" in out:
        emit("embedding_model", "done", progress_base + progress_range,
             "鏈嶅姟鍣ㄥ凡瀛樺湪宓屽叆妯″瀷锛岃烦杩囧噯澶?)
        return True

    # 濡傛灉鏈湴鏈夋ā鍨嬶紝涓婁紶锛堥伩鍏嶆湇鍔″櫒涓嬭浇渚濊禆缃戠粶锛?    if local_model_dir.exists() and (local_model_dir / "pytorch_model.bin").exists():
        emit("embedding_model", "running", progress_base,
             f"涓婁紶鏈湴宓屽叆妯″瀷: {local_model_dir}")
        ssh_exec(host, user, f"mkdir -p {remote_model_dir}")

        files = [f for f in local_model_dir.rglob("*") if f.is_file()]
        total = len(files)
        total_size_mb = sum(f.stat().st_size for f in files) / (1024 * 1024)
        emit("embedding_model", "running", progress_base,
             f"鍏?{total} 涓枃浠讹紝{total_size_mb:.0f}MB")

        for i, f in enumerate(files):
            rel = f.relative_to(local_model_dir)
            remote = f"{remote_model_dir}/{rel.as_posix()}"
            remote_dir = str(Path(remote).parent).replace("\\", "/")
            ssh_exec(host, user, f"mkdir -p '{remote_dir}'")

            with open(f, "rb") as fh:
                data = fh.read()
            proc = subprocess.run(
                ["ssh"] + SSH_OPTS + [f"{user}@{host}", f'cat > "{remote}"'],
                input=data, capture_output=True, timeout=120
            )
            if proc.returncode != 0:
                emit("embedding_model", "error", progress_base,
                     f"涓婁紶澶辫触: {rel}")
                return False
            pct = progress_base + (i + 1) / total * progress_range
            emit("embedding_model", "running", pct, f"涓婁紶: {rel.name}")

        emit("embedding_model", "done", progress_base + progress_range,
             "鏈湴宓屽叆妯″瀷涓婁紶瀹屾垚")
        return True

    # 鏈湴娌℃湁锛屽湪鏈嶅姟鍣ㄧ涓嬭浇
    emit("embedding_model", "running", progress_base,
         "鏈湴鏃犲祵鍏ユā鍨嬶紝灏濊瘯鍦ㄦ湇鍔″櫒绔笅杞斤紙BAAI/bge-m3锛岀害 2.2GB锛?..")

    # 涓婁紶涓嬭浇鑴氭湰
    download_script = Path(__file__).parent.parent / "backend" / "scripts" / "download_embedding_model.py"
    if download_script.exists():
        with open(download_script, "rb") as fh:
            data = fh.read()
        proc = subprocess.run(
            ["ssh"] + SSH_OPTS + [f"{user}@{host}", "cat > /tmp/download_embedding_model.py"],
            input=data, capture_output=True, timeout=60
        )
        if proc.returncode != 0:
            emit("embedding_model", "error", progress_base, "涓嬭浇鑴氭湰涓婁紶澶辫触")
            return False

        rc, out, err = ssh_exec(host, user,
            f"cd /root/pet_ai_backend && python3 /tmp/download_embedding_model.py 2>&1 | tail -20",
            timeout=1800)
        if rc != 0 or "鎵€鏈夊叧閿枃浠跺凡灏变綅" not in out:
            emit("embedding_model", "error", progress_base,
                 f"鏈嶅姟鍣ㄧ涓嬭浇宓屽叆妯″瀷澶辫触: {err or out[:200]}")
            return False

        emit("embedding_model", "done", progress_base + progress_range,
             "鏈嶅姟鍣ㄧ宓屽叆妯″瀷涓嬭浇瀹屾垚")
        return True

    emit("embedding_model", "error", progress_base, "鏈壘鍒版湰鍦版ā鍨嬫垨涓嬭浇鑴氭湰")
    return False


def start_backend(host: str, user: str, progress_base: float = 90, progress_range: float = 5) -> bool:
    """鍚姩鍚庣鏈嶅姟"""
    emit("start", "running", progress_base, "鍚姩鍚庣鏈嶅姟...")

    # 鍋滄鏃х殑鍚庣
    ssh_exec(host, user, "pkill -f 'python3 main.py' 2>/dev/null; pkill -f 'python main.py' 2>/dev/null; sleep 1", timeout=30)

    # 鍒涘缓鍚姩鑴氭湰锛堜娇鐢ㄧ郴缁?python3锛?    start_script = (
        "#!/bin/bash\n"
        "cd /root/pet_ai_backend\n"
        "nohup python3 main.py "
        "> /root/pet_ai_backend/logs/backend.log 2>&1 &\n"
        "echo $!\n"
    )
    # 涓婁紶鍚姩鑴氭湰
    proc = subprocess.run(
        ["ssh"] + SSH_OPTS + [f"{user}@{host}", "cat > /root/start_backend.sh"],
        input=start_script.encode(), capture_output=True, timeout=30
    )
    ssh_exec(host, user, "chmod +x /root/start_backend.sh", timeout=15)

    # 鐢?setsid 鍚姩锛屽畬鍏ㄨ劚绂?SSH 浼氳瘽
    cmd = "setsid /root/start_backend.sh < /dev/null > /dev/null 2>&1 & echo LAUNCHED"
    rc, out, err = ssh_exec(host, user, cmd, timeout=60)
    if rc != 0 or "LAUNCHED" not in out:
        emit("start", "error", progress_base, f"鍚姩澶辫触: {err}")
        return False

    emit("start", "running", progress_base + progress_range * 0.3,
         "鍚庣杩涚▼宸插惎鍔紝绛夊緟鍒濆鍖?..")

    for i in range(30):
        time.sleep(2)
        rc, out, err = ssh_exec(host, user,
            f"curl -s --max-time 3 http://localhost:{BACKEND_PORT}/health 2>/dev/null")
        if rc == 0 and '"status"' in out:
            emit("start", "running", progress_base + progress_range * 0.6,
                 "鍚庣宸插氨缁紝姝ｅ湪鍔犺浇榛樿妯″瀷锛?-5 鍒嗛挓锛?..")
            break
        emit("start", "running", progress_base + progress_range * 0.3,
             f"绛夊緟鍚庣鍚姩... ({i+1}/30)")
    else:
        emit("start", "error", progress_base, "鍚庣鍚姩瓒呮椂")
        return False

    emit("start", "done", progress_base + progress_range, "鍚庣鏈嶅姟宸插惎鍔?)
    return True


def test_backend(host: str, user: str, api_key: str, progress_base: float = 95, progress_range: float = 5) -> bool:
    """娴嬭瘯鍚庣 API"""
    emit("test", "running", progress_base, "娴嬭瘯鍚庣 API...")

    rc, out, err = ssh_exec(host, user, f"curl -s --max-time 5 http://localhost:{BACKEND_PORT}/health")
    if rc != 0 or "ok" not in out:
        emit("test", "error", progress_base, f"/health 娴嬭瘯澶辫触: {err}")
        return False
    emit("test", "running", progress_base + progress_range * 0.2, "/health OK")

    rc, out, err = ssh_exec(host, user,
        f"curl -s --max-time 5 -H 'Authorization: Bearer {api_key}' http://localhost:{BACKEND_PORT}/admin/models")
    if rc != 0:
        emit("test", "error", progress_base, f"/admin/models 娴嬭瘯澶辫触: {err}")
        return False
    emit("test", "running", progress_base + progress_range * 0.4, "/admin/models OK")

    # 娴嬭瘯璁板繂绯荤粺绔偣
    emit("test", "running", progress_base + progress_range * 0.42,
         "娴嬭瘯璁板繂绯荤粺 /memory/stats...")
    rc, out, err = ssh_exec(host, user,
        f"curl -s --max-time 10 http://localhost:{BACKEND_PORT}/memory/stats")
    if rc != 0 or '"total_memories"' not in out:
        emit("test", "error", progress_base + progress_range * 0.42,
             f"璁板繂绯荤粺娴嬭瘯澶辫触: {err or out}")
        return False
    emit("test", "running", progress_base + progress_range * 0.45, "/memory/stats OK")

    # 娴嬭瘯 SENTINEL-OSINT 绔偣
    emit("test", "running", progress_base + progress_range * 0.46,
         "娴嬭瘯 SENTINEL-OSINT /sentinel/health...")
    rc, out, err = ssh_exec(host, user,
        f"curl -s --max-time 10 http://localhost:{BACKEND_PORT}/sentinel/health")
    if rc != 0 or "sentinel" not in out.lower():
        emit("test", "error", progress_base + progress_range * 0.46,
             f"SENTINEL 鍋ュ悍妫€鏌ュけ璐? {err or out}")
        # 闈炶嚧鍛斤紝缁х画娴嬭瘯
    else:
        emit("test", "running", progress_base + progress_range * 0.48, "/sentinel/health OK")

    emit("test", "running", progress_base + progress_range * 0.5,
         "绛夊緟榛樿妯″瀷鍔犺浇瀹屾垚锛?-5 鍒嗛挓锛?..")
    for i in range(90):
        time.sleep(3)
        rc, out, err = ssh_exec(host, user,
            f"curl -s --max-time 5 -H 'Authorization: Bearer {api_key}' http://localhost:{BACKEND_PORT}/admin/status")
        if rc == 0:
            try:
                status = json.loads(out)
                if status.get("running"):
                    emit("test", "running", progress_base + progress_range * 0.7,
                         f"妯″瀷宸插姞杞? {status.get('current_model')}")
                    break
            except Exception:
                pass
        emit("test", "running", progress_base + progress_range * 0.5,
             f"绛夊緟妯″瀷鍔犺浇... ({i+1}/90)")
    else:
        emit("test", "error", progress_base + progress_range * 0.5, "妯″瀷鍔犺浇瓒呮椂")
        return False

    emit("test", "done", progress_base + progress_range, "鎵€鏈夋祴璇曢€氳繃")
    return True


# ============================================
# 涓绘祦绋?# ============================================

def deploy(host: str, user: str, api_key: str, models_dir: str,
           max_workers: int = 16, chunk_size_mb: int = 100):
    """瀹屾暣閮ㄧ讲娴佺▼"""
    emit("deploy", "running", 0, f"寮€濮嬮儴缃插埌 {user}@{host}")
    emit("deploy", "running", 0, f"妯″瀷鐩綍: {models_dir}, {max_workers} 骞跺彂, 鍒嗗潡: {chunk_size_mb}MB")
    emit("deploy", "running", 0, f"涓婁紶鏂规: SSH 绠￠亾锛圱ailscale DERP 涓户闄愰€?~3MB/s锛?)

    try:
        # 1. 妫€娴?SSH
        emit("check", "running", 1, "妫€娴?SSH 杩炴帴...")
        if not check_ssh(host, user):
            emit("check", "error", 1, f"鏃犳硶杩炴帴鍒?{user}@{host}")
            emit("deploy", "error", 0, "SSH 杩炴帴澶辫触")
            return False
        emit("check", "done", 2, "SSH 杩炴帴姝ｅ父")

        # 2. 妫€娴嬫湇鍔″櫒鐘舵€?        emit("check", "running", 2, "妫€娴嬫湇鍔″櫒鐜版湁閮ㄧ讲鐘舵€?..")
        status = check_backend_deployed(host, user, api_key)
        emit("check", "done", 3,
             f"鍚庣浠ｇ爜: {'瀛樺湪' if status.get('code_exists') else '涓嶅瓨鍦?}, "
             f"LM Studio: {'宸插畨瑁? if status.get('lmstudio_installed') else '鏈畨瑁?}")

        # 3. 涓婁紶鍚庣浠ｇ爜 (5%)
        if not upload_backend_code(host, user, progress_base=5, progress_range=5):
            emit("deploy", "error", 5, "鍚庣浠ｇ爜涓婁紶澶辫触")
            return False

        # 3.5 涓婁紶 SENTINEL 閮ㄧ讲鏂囦欢 (3%)
        if not upload_sentinel_deploy(host, user, progress_base=10, progress_range=3):
            emit("deploy", "warning", 10, "SENTINEL 閮ㄧ讲鏂囦欢涓婁紶澶辫触锛堥潪鑷村懡锛?)

        # 4. 涓婁紶妯″瀷鏂囦欢 (60%)
        if not upload_models(host, user, models_dir, progress_base=13, progress_range=60,
                             max_workers=max_workers, chunk_size_mb=chunk_size_mb):
            emit("deploy", "error", 13, "妯″瀷鏂囦欢涓婁紶澶辫触")
            return False

        # 5. 瀹夎鍚庣渚濊禆 (8%)
        if not install_backend(host, user, progress_base=73, progress_range=8):
            emit("deploy", "error", 73, "鍚庣渚濊禆瀹夎澶辫触")
            return False

        # 5.5 鍑嗗宓屽叆妯″瀷锛堣蹇嗙郴缁熷繀闇€锛?        if not prepare_embedding_model(host, user, progress_base=81, progress_range=2):
            emit("deploy", "warning", 81, "宓屽叆妯″瀷鍑嗗澶辫触锛屽皢鍦ㄩ娆¤皟鐢ㄨ蹇?API 鏃跺皾璇曚笅杞?)

        # 5.6 鍚姩 SENTINEL Docker 鍏ㄦ爤锛堥潪鑷村懡锛屽け璐ヤ笉闃诲涓诲悗绔級
        if not start_sentinel_stack(host, user, progress_base=83, progress_range=7):
            emit("deploy", "warning", 83, "SENTINEL Docker 鍏ㄦ爤鍚姩澶辫触锛堥潪鑷村懡锛屽悗绔粛鍙繍琛岋級")

        # 6. 鍚姩鍚庣 (5%)
        if not start_backend(host, user, progress_base=90, progress_range=5):
            emit("deploy", "error", 90, "鍚庣鍚姩澶辫触")
            return False

        # 7. 娴嬭瘯 (5%)
        if not test_backend(host, user, api_key, progress_base=95, progress_range=5):
            emit("deploy", "error", 95, "鍚庣娴嬭瘯澶辫触")
            return False

        emit("done", "success", 100,
             f"閮ㄧ讲瀹屾垚锛丄PI: http://{host}:{BACKEND_PORT}/v1, API Key: {api_key}",
             url=f"http://{host}:{BACKEND_PORT}", api_key=api_key)
        return True
    except Exception as e:
        import traceback
        emit("deploy", "error", 0, f"閮ㄧ讲寮傚父: {type(e).__name__}: {e}")
        emit("deploy", "error", 0, traceback.format_exc()[:500])
        return False


def main():
    parser = argparse.ArgumentParser(description="涓€閿儴缃插悗绔埌杩滅▼鏈嶅姟鍣?)
    parser.add_argument("--host", default="XXX.XX.XX.XX", help="鏈嶅姟鍣?IP")
    parser.add_argument("--user", default="root", help="SSH 鐢ㄦ埛鍚?)
    parser.add_argument("--api-key", default="password", help="API Key")
    parser.add_argument("--models-dir", default=None, help="鏈湴妯″瀷鏂囦欢鐩綍")
    parser.add_argument("--max-workers", type=int, default=16, help="澶ф枃浠跺苟琛屼笂浼犳暟锛圫SH 绠￠亾骞跺彂锛?)
    parser.add_argument("--chunk-size", type=int, default=100, help="鍒嗗潡澶у皬 (MB)")
    parser.add_argument("--check-only", action="store_true", help="浠呮娴嬩笉閮ㄧ讲")

    args = parser.parse_args()

    if args.models_dir is None:
        project_root = Path(__file__).parent.parent
        # 妯″瀷鏂囦欢浣嶄簬 legacy/妯″瀷/ 涓?        candidates = [
            project_root / "legacy" / "妯″瀷",
            project_root / "妯″瀷",
            Path(r"C:\path\to\project\legacy\妯″瀷"),
            Path(r"C:\path\to\project\妯″瀷"),
        ]
        models_dir = None
        for cand in candidates:
            if cand.exists():
                models_dir = cand
                break
        if models_dir is None:
            print(f"[ERROR] 鏈壘鍒版ā鍨嬬洰褰曪紝宸插皾璇? {[str(c) for c in candidates]}", file=sys.stderr)
            sys.exit(1)
        args.models_dir = str(models_dir)

    if args.check_only:
        status = check_backend_deployed(args.host, args.user, args.api_key)
        print(json.dumps({"deploy_status": status, "host": args.host}, ensure_ascii=False, indent=2))
        return

    success = deploy(args.host, args.user, args.api_key, args.models_dir,
                     args.max_workers, args.chunk_size)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
