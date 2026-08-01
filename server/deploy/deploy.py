"""一键部署脚本（本地执行，用于初始化和启动服务器端）

功能：
1. 检查 Python 版本（要求 3.10+）
2. 安装依赖（pip install -r requirements.txt）
3. 初始化数据库（执行 init_db.sql，创建 petfox 数据库和 petuser 用户）
4. 检查 LM Studio 连接（http://127.0.0.1:1234）
5. 检查 SearXNG 连接
6. 启动服务器（python main.py）

命令行参数：
    --install   — 安装依赖
    --init-db   — 初始化数据库
    --check     — 检查环境
    --start     — 启动服务
    --all       — 执行所有步骤

使用方法：
    python deploy.py --all
    python deploy.py --check
    python deploy.py --start
"""
import os
import sys
import time
import argparse
import subprocess
import urllib.request
import urllib.error
from pathlib import Path

# ============================================
# 路径配置（基于 __file__，迁移友好）
# ============================================
_DEPLOY_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _DEPLOY_DIR.parent / "backend"
_REQUIREMENTS = _BACKEND_DIR / "requirements.txt"
_INIT_SQL = _DEPLOY_DIR / "init_db.sql"
_DEPLOY_REQUIREMENTS = _DEPLOY_DIR / "requirements.txt"
_MAIN_PY = _BACKEND_DIR / "main.py"

# 服务配置（与 config.py 对齐）
LMSTUDIO_URL = os.environ.get("LMSTUDIO_URL", "http://127.0.0.1:1234")
SEARXNG_URL = os.environ.get("SEARXNG_URL", "http://127.0.0.1:8888")
BACKEND_PORT = 9000

# PostgreSQL 配置（与 init_db.sql 对齐）
PG_HOST = os.environ.get("PG_HOST", "localhost")
PG_PORT = os.environ.get("PG_PORT", "5432")
PG_SUPERUSER = os.environ.get("PG_SUPERUSER", "postgres")
PG_DB_NAME = "petfox"
PG_USER = "petuser"
PG_PASSWORD = "password"


# ============================================
# 日志输出
# ============================================
def log_info(msg: str):
    """输出信息日志"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [INFO] {msg}", flush=True)


def log_ok(msg: str):
    """输出成功日志"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [ OK ] {msg}", flush=True)


def log_warn(msg: str):
    """输出警告日志"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [WARN] {msg}", flush=True)


def log_error(msg: str):
    """输出错误日志"""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [FAIL] {msg}", flush=True)


# ============================================
# 步骤 1：检查 Python 版本
# ============================================
def check_python_version() -> bool:
    """检查 Python 版本是否 >= 3.10"""
    log_info("检查 Python 版本...")
    version = sys.version_info
    log_info(f"当前 Python 版本: {version.major}.{version.minor}.{version.micro}")
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        log_error(f"Python 版本过低，要求 3.10+，当前 {version.major}.{version.minor}")
        return False
    log_ok(f"Python 版本符合要求（{version.major}.{version.minor}.{version.micro}）")
    return True


# ============================================
# 步骤 2：安装依赖
# ============================================
def install_dependencies() -> bool:
    """安装 Python 依赖"""
    log_info("安装 Python 依赖...")

    # 优先安装后端 requirements.txt
    if not _REQUIREMENTS.exists():
        log_error(f"requirements.txt 不存在: {_REQUIREMENTS}")
        return False

    log_info(f"安装后端依赖: {_REQUIREMENTS}")
    cmd = [sys.executable, "-m", "pip", "install", "-r", str(_REQUIREMENTS)]
    rc = _run_command(cmd)
    if rc != 0:
        log_error("后端依赖安装失败")
        return False
    log_ok("后端依赖安装完成")

    # 安装部署工具依赖（可选，非致命）
    if _DEPLOY_REQUIREMENTS.exists():
        log_info(f"安装部署工具依赖: {_DEPLOY_REQUIREMENTS}")
        cmd = [sys.executable, "-m", "pip", "install", "-r", str(_DEPLOY_REQUIREMENTS)]
        rc = _run_command(cmd)
        if rc != 0:
            log_warn("部署工具依赖安装失败（非致命）")
        else:
            log_ok("部署工具依赖安装完成")
    else:
        log_info(f"无部署工具依赖文件: {_DEPLOY_REQUIREMENTS}")

    return True


def _run_command(cmd: list, timeout: int = 600) -> int:
    """运行命令并实时打印输出，返回 returncode"""
    log_info(f"执行: {' '.join(str(c) for c in cmd[:5])}...")
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
        proc.wait(timeout=timeout)
        return proc.returncode
    except subprocess.TimeoutExpired:
        log_error(f"命令超时（{timeout}秒）: {cmd[:3]}")
        try:
            proc.kill()
        except Exception:
            pass
        return -1
    except FileNotFoundError as e:
        log_error(f"命令未找到: {e}")
        return -1


# ============================================
# 步骤 3：初始化数据库
# ============================================
def init_database() -> bool:
    """初始化 PostgreSQL 数据库

    执行 init_db.sql 创建 petfox 数据库和 petuser 用户，
    然后执行 backend/storage/schema.sql 创建表结构。
    """
    log_info("初始化 PostgreSQL 数据库...")

    # 检查 init_db.sql 是否存在
    if not _INIT_SQL.exists():
        log_error(f"init_db.sql 不存在: {_INIT_SQL}")
        return False

    # 检查 psql 是否可用
    try:
        psql_check = subprocess.run(
            ["psql", "--version"], capture_output=True, text=True
        )
    except FileNotFoundError:
        log_error("psql 命令未找到，请先安装 PostgreSQL 客户端工具")
        log_info("安装方法（Ubuntu/Debian）: apt-get install -y postgresql-client")
        log_info("安装方法（CentOS/RHEL）: yum install -y postgresql")
        log_info("安装方法（Windows）: 从 https://www.postgresql.org/download/windows/ 下载安装")
        return False
    if psql_check.returncode != 0:
        log_error("psql 命令执行失败，请检查 PostgreSQL 客户端工具是否正确安装")
        log_info("安装方法（Ubuntu/Debian）: apt-get install -y postgresql-client")
        log_info("安装方法（CentOS/RHEL）: yum install -y postgresql")
        return False

    log_info(f"psql 版本: {psql_check.stdout.strip()}")

    # 执行 init_db.sql（创建数据库和用户）
    log_info(f"执行 init_db.sql: {_INIT_SQL}")
    env = os.environ.copy()
    env["PGPASSWORD"] = os.environ.get("PG_SUPERUSER_PASSWORD", "")
    cmd = [
        "psql",
        "-h", PG_HOST,
        "-p", PG_PORT,
        "-U", PG_SUPERUSER,
        "-f", str(_INIT_SQL),
    ]
    result = subprocess.run(
        cmd, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        log_warn(f"init_db.sql 执行返回非 0（可能数据库/用户已存在）: {result.stderr[:200]}")
    else:
        log_ok("init_db.sql 执行完成")
    if result.stdout:
        log_info(f"psql 输出: {result.stdout[:500]}")

    # 执行 schema.sql 创建表结构
    schema_sql = _BACKEND_DIR / "storage" / "schema.sql"
    if not schema_sql.exists():
        log_error(f"schema.sql 不存在: {schema_sql}")
        return False

    log_info(f"执行 schema.sql: {schema_sql}")
    env["PGPASSWORD"] = PG_PASSWORD
    cmd = [
        "psql",
        "-h", PG_HOST,
        "-p", PG_PORT,
        "-U", PG_USER,
        "-d", PG_DB_NAME,
        "-f", str(schema_sql),
    ]
    result = subprocess.run(
        cmd, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        log_error(f"schema.sql 执行失败: {result.stderr[:300]}")
        return False
    log_ok("schema.sql 执行完成（表结构已创建）")
    return True


# ============================================
# 步骤 4：检查 LM Studio 连接
# ============================================
def check_lmstudio() -> bool:
    """检查 LM Studio 是否可用"""
    log_info(f"检查 LM Studio 连接: {LMSTUDIO_URL}")
    try:
        req = urllib.request.Request(f"{LMSTUDIO_URL}/v1/models", method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            if resp.status == 200:
                log_ok("LM Studio 连接正常")
                return True
            else:
                log_warn(f"LM Studio 返回非 200: {resp.status}")
                return False
    except urllib.error.URLError as e:
        log_warn(f"LM Studio 不可用: {e}")
        log_info("请确认 LM Studio daemon 已启动: lms daemon up")
        return False
    except Exception as e:
        log_warn(f"LM Studio 检查异常: {type(e).__name__}: {e}")
        return False


# ============================================
# 步骤 5：检查 SearXNG 连接
# ============================================
def check_searxng() -> bool:
    """检查 SearXNG 是否可用"""
    log_info(f"检查 SearXNG 连接: {SEARXNG_URL}")
    try:
        req = urllib.request.Request(SEARXNG_URL, method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            if resp.status == 200:
                log_ok("SearXNG 连接正常")
                return True
            else:
                log_warn(f"SearXNG 返回非 200: {resp.status}")
                return False
    except urllib.error.URLError as e:
        log_warn(f"SearXNG 不可用: {e}")
        log_info("请确认 SearXNG 已启动（默认端口 8888）")
        return False
    except Exception as e:
        log_warn(f"SearXNG 检查异常: {type(e).__name__}: {e}")
        return False


# ============================================
# 步骤 6：启动服务器
# ============================================
def start_backend() -> bool:
    """启动后端服务"""
    log_info("启动后端服务...")

    if not _MAIN_PY.exists():
        log_error(f"main.py 不存在: {_MAIN_PY}")
        return False

    log_info(f"启动: cd {_BACKEND_DIR} && python main.py")
    log_info(f"监听端口: {BACKEND_PORT}")
    log_info("按 Ctrl+C 停止服务")

    # 使用 subprocess 启动，继承 stdout/stderr
    try:
        proc = subprocess.Popen(
            [sys.executable, "main.py"],
            cwd=str(_BACKEND_DIR),
        )
        log_ok(f"后端服务已启动，PID={proc.pid}")

        # 等待进程结束（或被 Ctrl+C 中断）
        proc.wait()
        log_info(f"后端服务退出，returncode={proc.returncode}")
        return proc.returncode == 0
    except KeyboardInterrupt:
        log_info("收到中断信号，停止后端服务...")
        try:
            proc.terminate()
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_ok("后端服务已停止")
        return True
    except Exception as e:
        log_error(f"启动失败: {type(e).__name__}: {e}")
        return False


# ============================================
# 环境检查（汇总）
# ============================================
def check_environment() -> bool:
    """检查所有环境依赖"""
    log_info("=" * 60)
    log_info("环境检查")
    log_info("=" * 60)

    results = []

    # Python 版本
    results.append(("Python 版本", check_python_version()))

    # LM Studio
    results.append(("LM Studio", check_lmstudio()))

    # SearXNG
    results.append(("SearXNG", check_searxng()))

    # PostgreSQL（psql 可用性）
    try:
        psql_check = subprocess.run(
            ["psql", "--version"], capture_output=True, text=True
        )
        psql_ok = psql_check.returncode == 0
    except FileNotFoundError:
        psql_ok = False
    results.append(("PostgreSQL 客户端", psql_ok))

    # 汇总
    log_info("=" * 60)
    log_info("环境检查结果：")
    all_ok = True
    for name, ok in results:
        status = "[ OK ]" if ok else "[FAIL]"
        print(f"  {status} {name}")
        if not ok:
            all_ok = False
    log_info("=" * 60)

    if all_ok:
        log_ok("所有环境检查通过")
    else:
        log_warn("部分环境检查未通过（非致命错误可继续启动，相关功能将降级）")

    return all_ok


# ============================================
# 主流程
# ============================================
def run_all() -> bool:
    """执行所有部署步骤"""
    log_info("=" * 60)
    log_info("开始一键部署")
    log_info("=" * 60)

    # 1. 检查 Python 版本
    if not check_python_version():
        return False

    # 2. 安装依赖
    if not install_dependencies():
        return False

    # 3. 初始化数据库（失败非致命，数据库可能已初始化）
    if not init_database():
        log_warn("数据库初始化失败（非致命，可能已初始化）")

    # 4. 检查环境
    check_environment()

    # 5. 启动服务
    return start_backend()


def main():
    parser = argparse.ArgumentParser(
        description="桌面宠物 AI 服务器端一键部署脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例：
    python deploy.py --all        # 执行所有步骤
    python deploy.py --check      # 仅检查环境
    python deploy.py --install    # 仅安装依赖
    python deploy.py --init-db    # 仅初始化数据库
    python deploy.py --start      # 仅启动服务
""",
    )
    parser.add_argument("--install", action="store_true", help="安装依赖")
    parser.add_argument("--init-db", action="store_true", help="初始化数据库")
    parser.add_argument("--check", action="store_true", help="检查环境")
    parser.add_argument("--start", action="store_true", help="启动服务")
    parser.add_argument("--all", action="store_true", help="执行所有步骤")

    args = parser.parse_args()

    # 无参数时显示帮助
    if not any([args.install, args.init_db, args.check, args.start, args.all]):
        parser.print_help()
        return

    success = True

    if args.all:
        success = run_all()
    else:
        if args.install:
            success = check_python_version() and install_dependencies()
        if success and args.init_db:
            success = init_database()
        if success and args.check:
            check_environment()
        if success and args.start:
            success = start_backend()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
