# 网络通道服务端备份

## 服务器配置

- **CPU**: 2 × AMD EPYC 7R32 48-Core = 96 核 / 192 线程
- **内存**: 1 TB RAM
- **网络**: Tailscale 内网 IP `XXX.XX.XX.XX`（对称 NAT，走 DERP 中继，限速 ~2.4 MB/s）
- **系统**: Linux

## 文件清单

| 文件 | 说明 |
|------|------|
| `server_setup.sh` | 服务端环境准备脚本（编译安装 zpaqfranz/zpaq/zstd + 工作目录） |

## 服务端工具版本（实测）

- `zpaqfranz` v64.8j-JIT,SFTP-L,HW SHA1/2,4 (2026-06-29) - `/usr/local/bin/zpaqfranz`
- `zpaq` v7.15 (Matt Mahoney 原版) - `/usr/local/bin/zpaq`
- `zstd` v1.5.5+ - `/root/anaconda3/bin/zstd`（或 `/usr/local/bin/zstd`）
- `sha256sum` - `/usr/bin/sha256sum`
- `tar` - `/usr/bin/tar`

## 服务端工作目录

```
/root/net_channel/
├── raw.tar              # 客户端上传的原始 tar
├── archive.zpaq         # zpaqfranz -m5 归档文件
└── 网络传输速度测试文件夹/  # 解 tar 后的文件夹（多文件并行归档用）
```

## 服务端执行的命令（由客户端通过 SSH 发起）

网络通道是**客户端驱动**架构：服务端不需要独立运行的守护进程，所有操作都由客户端 `legacy/net_channel/net_channel.py` 通过 SSH 远程执行。

### 上传时服务端执行
```bash
# 1. 接收 zstd 压缩流并解压为 raw.tar
zstd -d -T0 -c > /root/net_channel/raw.tar

# 2. SHA256 校验
sha256sum /root/net_channel/raw.tar

# 3. 解 tar + zpaqfranz 归档（多文件并行）
cd /root/net_channel
tar xf raw.tar -C /root/net_channel
zpaqfranz a archive.zpaq '网络传输速度测试文件夹' -method 5 -threads 96 -force

# 4. 查询归档大小
stat -c %s /root/net_channel/archive.zpaq
```

### 下载时服务端执行
```bash
# 1. zpaqfranz 解档（多文件并行）
cd /root/net_channel
rm -rf '网络传输速度测试文件夹'
zpaqfranz x archive.zpaq -threads 96 -force

# 2. 重新 tar 打包 + SHA256
cd /root/net_channel
rm -f raw.tar
tar -cf raw.tar -C /root/net_channel '网络传输速度测试文件夹'
sha256sum /root/net_channel/raw.tar

# 3. zstd 压缩流输出给客户端
zstd -T0 -19 -c -q /root/net_channel/raw.tar
```

## 部署步骤

1. SSH 登录服务器：`ssh root@XXX.XX.XX.XX`
2. 上传并执行环境准备脚本：
   ```bash
   # 从本地推送
   scp server/net_channel/server_setup.sh root@XXX.XX.XX.XX:/tmp/
   ssh root@XXX.XX.XX.XX "bash /tmp/server_setup.sh"
   ```
3. 验证工具可用：
   ```bash
   ssh root@XXX.XX.XX.XX "which zstd zpaqfranz sha256sum tar && nproc --all"
   ```
   预期输出包含 `/usr/local/bin/zpaqfranz` 和 `192`

## 关键参数（与服务端相关）

| 参数 | 值 | 说明 |
|------|-----|------|
| `ZPAQ_CMD` | `zpaqfranz` | 服务端归档命令（兼容 zpaq，略快） |
| `ZPAQ_METHOD` | `5` | zpaq 压缩等级（-m5，用户明确要求） |
| `ZPAQ_THREADS` | `96` | 归档/解档线程数（192 线程留一半给系统） |
| `ZSTD_THREADS` | `0` | zstd 线程数（-T0 = 自动检测全部核心） |
| `ZSTD_LEVEL` | `19` | zstd 压缩等级（传输时预压） |
