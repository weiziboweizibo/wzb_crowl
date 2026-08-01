# 从客户端上传 docling-main 和 MinerU-master 源码到服务器
# 混合工具架构：服务器端需要 docling/MinerU 源码进行文档解析
#
# 用法：
#   .\upload_doc_parser.ps1
#
# 前置条件：
#   - 已配置 SSH 免密登录到 XXX.XX.XX.XX
#   - 客户端存在 legacy/docling-main 和 legacy/MinerU-master 目录

$ErrorActionPreference = "Stop"

# 服务器配置
$ServerHost = "XXX.XX.XX.XX"
$ServerUser = "root"
$ServerDir = "/root/pet_ai_backend"

# 客户端源码路径
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$DoclingSource = Join-Path $ProjectRoot "legacy\docling-main"
$MineruSource = Join-Path $ProjectRoot "legacy\MinerU-master"

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  上传文档解析源码到服务器（混合工具部署）" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "服务器: ${ServerUser}@${ServerHost}:${ServerDir}"
Write-Host "docling 源码: $DoclingSource"
Write-Host "MinerU 源码: $MineruSource"
Write-Host ""

# ============================================
# 1. 检查客户端源码是否存在
# ============================================
Write-Host "===== 1. 检查客户端源码 =====" -ForegroundColor Yellow

$DoclingMissing = $false
$MineruMissing = $false

if (-not (Test-Path $DoclingSource)) {
    Write-Host "[警告] docling 源码不存在: $DoclingSource" -ForegroundColor Red
    $DoclingMissing = $true
} else {
    Write-Host "[OK] docling 源码存在" -ForegroundColor Green
}

if (-not (Test-Path $MineruSource)) {
    Write-Host "[警告] MinerU 源码不存在: $MineruSource" -ForegroundColor Red
    $MineruMissing = $true
} else {
    Write-Host "[OK] MinerU 源码存在" -ForegroundColor Green
}

if ($DoclingMissing -and $MineruMissing) {
    Write-Host ""
    Write-Host "[错误] docling 和 MinerU 源码均不存在，无法上传。" -ForegroundColor Red
    exit 1
}
Write-Host ""

# ============================================
# 2. 确保服务器目标目录存在
# ============================================
Write-Host "===== 2. 确保服务器目标目录存在 =====" -ForegroundColor Yellow
ssh ${ServerUser}@${ServerHost} "mkdir -p ${ServerDir}"
if ($LASTEXITCODE -ne 0) {
    Write-Host "[错误] 无法连接到服务器或创建目录失败" -ForegroundColor Red
    exit 1
}
Write-Host "[OK] 服务器目录已就绪: $ServerDir"
Write-Host ""

# ============================================
# 3. 上传 docling-main
# ============================================
if (-not $DoclingMissing) {
    Write-Host "===== 3. 上传 docling-main =====" -ForegroundColor Yellow
    # 使用 scp 递归上传，排除 .git、__pycache__、*.pyc 等
    $DoclingBasename = Split-Path -Leaf $DoclingSource
    Write-Host "上传中: $DoclingSource -> ${ServerDir}/${DoclingBasename}"
    Write-Host "(这可能需要几分钟，取决于源码大小...)"
    
    # 先删除服务器上的旧目录（避免冲突）
    ssh ${ServerUser}@${ServerHost} "rm -rf ${ServerDir}/${DoclingBasename}"
    
    # 使用 rsync 如果可用，否则用 scp
    $rsyncAvailable = Get-Command rsync -ErrorAction SilentlyContinue
    if ($rsyncAvailable) {
        rsync -avz --progress `
            --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' `
            --exclude='.pytest_cache' --exclude='*.egg-info' `
            --exclude='build' --exclude='dist' `
            "${DoclingSource}/" "${ServerUser}@${ServerHost}:${ServerDir}/${DoclingBasename}/"
    } else {
        # Windows 没有 rsync，使用 scp
        scp -r $DoclingSource "${ServerUser}@${ServerHost}:${ServerDir}/"
    }
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] docling-main 上传完成" -ForegroundColor Green
    } else {
        Write-Host "[警告] docling-main 上传失败" -ForegroundColor Red
    }
    Write-Host ""
}

# ============================================
# 4. 上传 MinerU-master
# ============================================
if (-not $MineruMissing) {
    Write-Host "===== 4. 上传 MinerU-master =====" -ForegroundColor Yellow
    $MineruBasename = Split-Path -Leaf $MineruSource
    Write-Host "上传中: $MineruSource -> ${ServerDir}/${MineruBasename}"
    Write-Host "(这可能需要几分钟，取决于源码大小...)"
    
    # 先删除服务器上的旧目录
    ssh ${ServerUser}@${ServerHost} "rm -rf ${ServerDir}/${MineruBasename}"
    
    $rsyncAvailable = Get-Command rsync -ErrorAction SilentlyContinue
    if ($rsyncAvailable) {
        rsync -avz --progress `
            --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' `
            --exclude='.pytest_cache' --exclude='*.egg-info' `
            --exclude='build' --exclude='dist' `
            "${MineruSource}/" "${ServerUser}@${ServerHost}:${ServerDir}/${MineruBasename}/"
    } else {
        scp -r $MineruSource "${ServerUser}@${ServerHost}:${ServerDir}/"
    }
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] MinerU-master 上传完成" -ForegroundColor Green
    } else {
        Write-Host "[警告] MinerU-master 上传失败" -ForegroundColor Red
    }
    Write-Host ""
}

# ============================================
# 5. 上传 document_parser.py（确保服务器端是最新版本）
# ============================================
Write-Host "===== 5. 同步 document_parser.py =====" -ForegroundColor Yellow
$DocumentParserLocal = Join-Path $ProjectRoot "server\backend\mcp\document_parser.py"
$DocumentParserRemote = "${ServerDir}/backend/mcp/document_parser.py"

if (Test-Path $DocumentParserLocal) {
    # 确保远程目录存在
    ssh ${ServerUser}@${ServerHost} "mkdir -p ${ServerDir}/backend/mcp"
    scp $DocumentParserLocal "${ServerUser}@${ServerHost}:${DocumentParserRemote}"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] document_parser.py 已同步" -ForegroundColor Green
    } else {
        Write-Host "[警告] document_parser.py 同步失败" -ForegroundColor Red
    }
} else {
    Write-Host "[警告] 本地 document_parser.py 不存在: $DocumentParserLocal" -ForegroundColor Red
}
Write-Host ""

# ============================================
# 6. 同步 file_tools.py
# ============================================
Write-Host "===== 6. 同步 file_tools.py =====" -ForegroundColor Yellow
$FileToolsLocal = Join-Path $ProjectRoot "server\backend\mcp\file_tools.py"
$FileToolsRemote = "${ServerDir}/backend/mcp/file_tools.py"

if (Test-Path $FileToolsLocal) {
    scp $FileToolsLocal "${ServerUser}@${ServerHost}:${FileToolsRemote}"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] file_tools.py 已同步" -ForegroundColor Green
    } else {
        Write-Host "[警告] file_tools.py 同步失败" -ForegroundColor Red
    }
} else {
    Write-Host "[警告] 本地 file_tools.py 不存在: $FileToolsLocal" -ForegroundColor Red
}
Write-Host ""

# ============================================
# 7. 同步 config.py
# ============================================
Write-Host "===== 7. 同步 config.py =====" -ForegroundColor Yellow
$ConfigLocal = Join-Path $ProjectRoot "server\backend\config.py"
$ConfigRemote = "${ServerDir}/backend/config.py"

if (Test-Path $ConfigLocal) {
    scp $ConfigLocal "${ServerUser}@${ServerHost}:${ConfigRemote}"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] config.py 已同步" -ForegroundColor Green
    } else {
        Write-Host "[警告] config.py 同步失败" -ForegroundColor Red
    }
} else {
    Write-Host "[警告] 本地 config.py 不存在: $ConfigLocal" -ForegroundColor Red
}
Write-Host ""

# ============================================
# 8. 总结
# ============================================
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  上传完成" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "下一步：在服务器上运行部署脚本安装依赖："
Write-Host "  ssh ${ServerUser}@${ServerHost}"
Write-Host "  cd ${ServerDir}"
Write-Host "  bash deploy/remote_setup_doc_parser.sh"
Write-Host ""
Write-Host "或直接执行："
Write-Host "  ssh ${ServerUser}@${ServerHost} 'cd ${ServerDir} && bash deploy/remote_setup_doc_parser.sh'"
Write-Host ""
Write-Host "部署完成后，重启后端服务使配置生效："
Write-Host "  ssh ${ServerUser}@${ServerHost} 'systemctl restart pet-ai-backend'"
Write-Host "  （或手动重启：cd ${ServerDir} && bash deploy/restart_backend.sh）"
