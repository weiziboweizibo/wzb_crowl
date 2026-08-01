#!/bin/bash
# 服务器端文档解析环境部署脚本 - 在 XXX.XX.XX.XX 上执行
# 功能: 创建隔离虚拟环境 + 安装 docling/MinerU 依赖 + 上传源码
#
# 混合工具架构：客户端上传文件到服务器 /hybrid/parse_document 端点，
# 服务器在隔离虚拟环境中调用 docling/MinerU 解析文档，返回 Markdown。
#
# 前置条件：
#   1. 主后端已通过 remote_install.sh 部署
#   2. docling-main 和 MinerU-master 源码已上传到 /root/pet_ai_backend/
#      （可通过 tar 打包上传）
#
# 用法：
#   chmod +x remote_setup_doc_parser.sh
#   ./remote_setup_doc_parser.sh

# 不使用 set -e，允许部分步骤失败（如 paddlepaddle 安装失败不影响整体）

BACKEND_DIR="/root/pet_ai_backend"
VENV_DIR="${BACKEND_DIR}/.doc_parser_venv"
DOCLING_SOURCE="${BACKEND_DIR}/docling-main"
MINERU_SOURCE="${BACKEND_DIR}/MinerU-master"
PYPI_MIRROR="-i https://pypi.tuna.tsinghua.edu.cn/simple"
# CPU-only PyTorch 安装源（避免下载 2GB+ GPU 版本，文档解析不需要 GPU）
TORCH_CPU_INDEX="--index-url https://download.pytorch.org/whl/cpu"

echo "=============================================="
echo "  文档解析环境部署（混合工具 - 服务器端）"
echo "=============================================="
echo "后端目录: ${BACKEND_DIR}"
echo "隔离 venv: ${VENV_DIR}"
echo "docling 源码: ${DOCLING_SOURCE}"
echo "MinerU 源码: ${MINERU_SOURCE}"
echo ""

cd "${BACKEND_DIR}"

# ============================================
# 1. 检查源码是否存在
# ============================================
echo "===== 1. 检查 docling/MinerU 源码 ====="
if [ ! -d "${DOCLING_SOURCE}" ]; then
    echo "[警告] docling 源码不存在: ${DOCLING_SOURCE}"
    echo "       请先上传 docling-main 目录"
    DOCLING_MISSING=1
else
    echo "[OK] docling 源码存在"
    DOCLING_MISSING=0
fi

if [ ! -d "${MINERU_SOURCE}" ]; then
    echo "[警告] MinerU 源码不存在: ${MINERU_SOURCE}"
    echo "       请先上传 MinerU-master 目录"
    MINERU_MISSING=1
else
    echo "[OK] MinerU 源码存在"
    MINERU_MISSING=0
fi

if [ "${DOCLING_MISSING}" = "1" ] && [ "${MINERU_MISSING}" = "1" ]; then
    echo ""
    echo "[错误] docling 和 MinerU 源码均不存在，无法继续部署。"
    echo "       请先上传源码后再运行本脚本。"
    exit 1
fi
echo ""

# ============================================
# 2. 创建隔离虚拟环境
# ============================================
echo "===== 2. 创建文档解析隔离虚拟环境 ====="
if [ -d "${VENV_DIR}" ]; then
    echo "虚拟环境已存在: ${VENV_DIR}"
    echo "如需重建，请先删除: rm -rf ${VENV_DIR}"
else
    # 确保 venv 模块可用（anaconda 环境下可能需要安装）
    if ! python3 -c "import venv" 2>/dev/null; then
        echo "[警告] python3 venv 模块不可用，尝试安装..."
        pip install virtualenv ${PYPI_MIRROR} 2>/dev/null || true
        python3 -m virtualenv "${VENV_DIR}" 2>/dev/null || {
            echo "[错误] 无法创建虚拟环境"
            exit 1
        }
    else
        python3 -m venv "${VENV_DIR}"
    fi
    echo "[OK] 虚拟环境已创建: ${VENV_DIR}"
fi

# 激活虚拟环境
source "${VENV_DIR}/bin/activate"

echo ""
echo "===== 3. 升级 pip ====="
pip install --upgrade pip ${PYPI_MIRROR}
echo ""

# ============================================
# 4. 安装 PyTorch CPU 版本（docling 和 MinerU 共同依赖）
# ============================================
echo "===== 4. 安装 PyTorch（CPU 版本，避免与 LM Studio 争抢 GPU） ====="
# 使用 CPU-only 安装源，避免下载 2GB+ 的 CUDA 版本
pip install ${TORCH_CPU_INDEX} \
    "torch>=2.1.0" \
    "torchvision" \
    "torchaudio" \
    2>&1 | tail -10 \
    || echo "[警告] PyTorch CPU 安装失败，尝试从 PyPI 镜像安装..."
# 如果 CPU 源失败，回退到 PyPI 镜像
if ! python -c "import torch" 2>/dev/null; then
    echo "回退到 PyPI 镜像安装 torch..."
    pip install ${PYPI_MIRROR} "torch>=2.1.0" "torchvision" "torchaudio" 2>&1 | tail -10 \
        || echo "[警告] PyTorch 安装失败，后续 docling/MinerU 可能无法运行"
fi
echo ""

# ============================================
# 5. 安装 docling
# ============================================
if [ "${DOCLING_MISSING}" = "0" ]; then
    echo "===== 5. 安装 docling（从源码 editable install） ====="
    cd "${DOCLING_SOURCE}"
    if [ -f "pyproject.toml" ] || [ -f "setup.py" ]; then
        pip install -e . ${PYPI_MIRROR} 2>&1 | tail -20 \
            || echo "[警告] docling editable install 失败，尝试 pip install"
        # 如果 editable install 失败，尝试直接 pip install
        if ! python -c "import docling" 2>/dev/null; then
            echo "尝试直接 pip install docling..."
            pip install docling ${PYPI_MIRROR} 2>&1 | tail -10 \
                || echo "[警告] docling 安装失败"
        fi
    else
        echo "[警告] docling 源码缺少 pyproject.toml/setup.py，尝试 pip install docling"
        pip install docling ${PYPI_MIRROR} 2>&1 | tail -10 \
            || echo "[警告] docling 安装失败"
    fi
    cd "${BACKEND_DIR}"
    echo ""
else
    echo "===== 5. 跳过 docling 安装（源码不存在） ====="
    echo ""
fi

# ============================================
# 6. 安装 MinerU
# ============================================
if [ "${MINERU_MISSING}" = "0" ]; then
    echo "===== 6. 安装 MinerU（从源码 editable install） ====="
    cd "${MINERU_SOURCE}"
    if [ -f "pyproject.toml" ] || [ -f "setup.py" ]; then
        pip install -e . ${PYPI_MIRROR} 2>&1 | tail -20 \
            || echo "[警告] MinerU editable install 失败，尝试 pip install"
        # 如果 editable install 失败，尝试直接 pip install
        if ! python -c "import mineru" 2>/dev/null; then
            echo "尝试直接 pip install mineru..."
            pip install mineru ${PYPI_MIRROR} 2>&1 | tail -10 \
                || echo "[警告] MinerU 安装失败"
        fi
    else
        echo "[警告] MinerU 源码缺少 pyproject.toml/setup.py，尝试 pip install mineru"
        pip install mineru ${PYPI_MIRROR} 2>&1 | tail -10 \
            || echo "[警告] MinerU 安装失败"
    fi
    cd "${BACKEND_DIR}"
    echo ""
else
    echo "===== 6. 跳过 MinerU 安装（源码不存在） ====="
    echo ""
fi

# ============================================
# 7. 安装 common 依赖
# ============================================
echo "===== 7. 安装通用依赖（PDF/Office 解析库） ====="
pip install ${PYPI_MIRROR} \
    "pypdfium2" \
    "doclayout-yolo" \
    "pdfplumber" \
    "python-docx" \
    "python-pptx" \
    "openpyxl" \
    "beautifulsoup4" \
    "lxml" \
    2>&1 | tail -10 \
    || echo "[警告] 部分通用依赖安装失败"
echo ""

# paddlepaddle 单独安装（可能对 Python 版本有要求）
echo "--- 安装 paddlepaddle（MinerU 依赖，可能较慢） ---"
pip install ${PYPI_MIRROR} "paddlepaddle" 2>&1 | tail -5 \
    || echo "[警告] paddlepaddle 安装失败（MinerU OCR 功能可能不可用）"
echo ""

# ============================================
# 8. 配置 HuggingFace 镜像
# ============================================
echo "===== 8. 配置 HuggingFace 镜像 ====="
# 设置环境变量（持久化到 /etc/environment）
if ! grep -q "HF_ENDPOINT" /etc/environment 2>/dev/null; then
    echo "HF_ENDPOINT=https://hf-mirror.com" >> /etc/environment
    echo "[OK] 已添加 HF_ENDPOINT 到 /etc/environment"
else
    echo "HF_ENDPOINT 已在 /etc/environment 中配置"
fi

# 在虚拟环境激活脚本中追加
ACTIVATE_SCRIPT="${VENV_DIR}/bin/activate"
if ! grep -q "HF_ENDPOINT" "${ACTIVATE_SCRIPT}" 2>/dev/null; then
    echo 'export HF_ENDPOINT="https://hf-mirror.com"' >> "${ACTIVATE_SCRIPT}"
    echo "[OK] 已在 activate 脚本中追加 HF_ENDPOINT"
fi
echo ""

# ============================================
# 9. 验证安装
# ============================================
echo "===== 9. 验证安装 ====="
echo "Python: $(python --version 2>&1)"
echo "虚拟环境: ${VIRTUAL_ENV}"
echo ""

echo "--- torch 验证 ---"
if python -c "import torch; print(f'torch {torch.__version__}, cuda={torch.cuda.is_available()}')" 2>/dev/null; then
    echo "[OK] torch 可用"
else
    echo "[失败] torch 不可用"
fi
echo ""

echo "--- docling 验证 ---"
DOCLING_OK=0
if python -c "import docling; print(f'docling 版本: {getattr(docling, \"__version__\", \"unknown\")}')" 2>/dev/null; then
    echo "[OK] docling 可用"
    DOCLING_OK=1
else
    # 尝试导入核心模块
    if python -c "from docling.document_converter import DocumentConverter; print('docling DocumentConverter 可用')" 2>/dev/null; then
        echo "[OK] docling DocumentConverter 可用"
        DOCLING_OK=1
    else
        echo "[失败] docling 不可用"
    fi
fi
echo ""

echo "--- MinerU 验证 ---"
MINERU_OK=0
if python -c "import mineru; print('MinerU 模块可用')" 2>/dev/null; then
    echo "[OK] MinerU 可用"
    MINERU_OK=1
else
    # MinerU 可能通过 CLI 方式可用
    if python -m mineru.cli.client --help >/dev/null 2>&1; then
        echo "[OK] MinerU CLI 可用"
        MINERU_OK=1
    else
        echo "[失败] MinerU 不可用（不影响 docling 和 python-docx 解析）"
    fi
fi
echo ""

echo "--- python-docx 验证 ---"
if python -c "import docx; print(f'python-docx 版本: {docx.__version__}')" 2>/dev/null; then
    echo "[OK] python-docx 可用"
else
    echo "[失败] python-docx 不可用"
fi
echo ""

# document_parser.py 路径修正：服务器上文件在 mcp/ 下，不是 backend/mcp/
DOC_PARSER_SCRIPT="${BACKEND_DIR}/mcp/document_parser.py"
echo "--- document_parser.py 验证 ---"
if [ -f "${DOC_PARSER_SCRIPT}" ]; then
    echo "[OK] document_parser.py 存在: ${DOC_PARSER_SCRIPT}"
    if python "${DOC_PARSER_SCRIPT}" --help >/dev/null 2>&1; then
        echo "[OK] document_parser.py 可执行"
    else
        echo "[警告] document_parser.py 执行异常（可能缺少依赖）"
    fi
else
    echo "[警告] document_parser.py 不存在: ${DOC_PARSER_SCRIPT}"
fi
echo ""

# ============================================
# 10. 总结
# ============================================
echo "=============================================="
echo "  部署完成"
echo "=============================================="
echo ""
echo "虚拟环境路径: ${VENV_DIR}"
echo "  - Python 解释器: ${VENV_DIR}/bin/python"
echo ""
echo "docling 状态:     $([ "${DOCLING_OK}" = "1" ] && echo "可用" || echo "不可用")"
echo "MinerU 状态:      $([ "${MINERU_OK}" = "1" ] && echo "可用" || echo "不可用")"
echo "python-docx 状态: $([ $(python -c 'import docx' 2>/dev/null && echo 1 || echo 0) = "1" ] && echo "可用" || echo "不可用")"
echo ""
echo "混合工具架构已就绪："
echo "  客户端上传文件 → POST /hybrid/parse_document"
echo "  服务器调用隔离 venv 中的 docling/MinerU 解析"
echo "  返回 Markdown 给客户端"
echo ""
echo "如需测试，可在服务器上运行:"
echo "  source ${VENV_DIR}/bin/activate"
echo "  python ${BACKEND_DIR}/mcp/document_parser.py --file_path <some.pdf> --backend auto"
echo ""
echo "注意：首次解析时，docling/MinerU 会自动从 HuggingFace 下载模型文件"
echo "      （已配置镜像 https://hf-mirror.com 加速下载）"
