# 上传本地 server/backend 到远程服务器并通过 systemd 重启后端服务
# 用法：在项目根目录执行  server\upload_backend.ps1
# 默认服务器：root@XXX.XX.XX.XX，部署目录 /root/pet_ai_backend
# 远程使用 systemd 服务 petfox-backend.service 管理生命周期

$ErrorActionPreference = "Stop"

$SERVER_HOST = "XXX.XX.XX.XX"
$SERVER_USER = "root"
$REMOTE_DIR = "/root/pet_ai_backend"
$SYSTEMD_SERVICE = "petfox-backend.service"

# 脚本所在目录 = server/
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$localBackend = Join-Path $scriptDir "backend"

if (-not (Test-Path $localBackend)) {
    Write-Error "本地后端代码目录不存在: $localBackend"
    exit 1
}

function Invoke-SshCmd($cmd) {
    $out = ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -o ConnectTimeout=15 `
        "${SERVER_USER}@${SERVER_HOST}" $cmd
    return $out
}

Write-Host "=== 准备上传后端代码到 ${SERVER_USER}@${SERVER_HOST}:${REMOTE_DIR} ===" -ForegroundColor Cyan

# 确保远程目录存在
Invoke-SshCmd "mkdir -p ${REMOTE_DIR}"

# 使用 scp -r 上传整个 backend 目录（覆盖旧文件）
Write-Host "正在上传 backend/ ..." -ForegroundColor Yellow
scp -r -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -o ConnectTimeout=15 `
    "${localBackend}\*" "${SERVER_USER}@${SERVER_HOST}:${REMOTE_DIR}/"

if ($LASTEXITCODE -ne 0) {
    Write-Error "SCP 上传失败 (exit=$LASTEXITCODE)"
    exit 1
}

Write-Host "=== 上传完成，准备通过 systemd 重启后端服务 ===" -ForegroundColor Cyan

# systemctl restart 会正确处理 stop -> start 的过渡；单独执行避免 SSH 会话在重启期间中断
Invoke-SshCmd "systemctl restart ${SYSTEMD_SERVICE}"
Write-Host "systemctl restart 已发送" -ForegroundColor Yellow

# 在本地等待，避免占用可能不稳定的 SSH 会话
Start-Sleep -Seconds 5

# 清理 systemd 未自动回收的 llama-server（理论上 restart 后会结束，但做双重保险）
Invoke-SshCmd "killall -9 llama-server 2>/dev/null ; true" | Out-Null

$active = Invoke-SshCmd "systemctl is-active ${SYSTEMD_SERVICE}"
Write-Host "服务状态: $active"

if ($active -notmatch "active") {
    Write-Error "后端服务未能进入 active 状态: $active"
    exit 1
}

Write-Host "=== 后端服务已重启，等待健康检查 ===" -ForegroundColor Cyan

# 等待并检查 /health（模型加载可能较慢，最多等待 120 秒）
$healthCmd = "curl -s --max-time 3 http://localhost:9000/health 2>/dev/null ; echo FAIL"
$healthOk = $false
for ($i = 1; $i -le 60; $i++) {
    Start-Sleep -Seconds 2
    $health = Invoke-SshCmd $healthCmd
    Write-Host "[$i/60] health: $health"
    if ($health -match '"status"') {
        Write-Host "=== 后端服务恢复健康 ===" -ForegroundColor Green
        $healthOk = $true
        break
    }
}

if (-not $healthOk) {
    Write-Error "后端服务健康检查未通过，请查看 ${REMOTE_DIR}/logs/backend.log 和 ${REMOTE_DIR}/logs/systemd_error.log"
    exit 1
}

# 额外检查 llama-server 数量与内存
$adminCmd = "curl -s --max-time 3 -H 'X-API-Key: password' http://localhost:9000/admin/status 2>/dev/null ; echo ADMIN_FAIL"
$adminStatus = Invoke-SshCmd $adminCmd
Write-Host "管理状态: $adminStatus"

Write-Host "=== 完成 ===" -ForegroundColor Green
