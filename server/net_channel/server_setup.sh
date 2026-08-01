#!/bin/bash
# 网络通道服务端环境准备脚本
# ============================================
# 服务器: 96C192T (2x AMD EPYC 7R32 48-Core), 1TB RAM
# 系统: Linux (CentOS/Ubuntu 通用)
#
# 功能：
#   1. 编译安装 zpaqfranz (v64.8j) - zpaq 兼容分支，归档略快
#   2. 编译安装 zpaq v7.15 (Matt Mahoney 原版) - 兼容备份
#   3. 编译安装 zstd v1.5.5+ (支持 -T0 多线程)
#   4. 创建工作目录 /root/net_channel
#   5. 验证所有工具可用
#
# 用法（在服务器执行）：
#   bash server_setup.sh
# ============================================

set -e

WORK_DIR="/root/net_channel"
ZPAQ_VERSION="7.15"
ZPAQFRANZ_VERSION="64.8j"

echo "==== [1/5] 安装编译依赖 ===="
if command -v apt &>/dev/null; then
    apt update -y
    apt install -y build-essential gcc g++ make curl wget git libgomp1
elif command -v yum &>/dev/null; then
    yum groupinstall -y "Development Tools"
    yum install -y curl wget git libgomp
else
    echo "未知包管理器，请手动安装 build-essential/gcc/g++/make/curl/wget/git"
fi

echo "==== [2/5] 编译安装 zpaq v${ZPAQ_VERSION} (原版) ===="
cd /tmp
rm -rf zpaq${ZPAQ_VERSION}
wget -q http://mattmahoney.net/zpaq/zpaq${ZPAQ_VERSION}.zip
unzip -q zpaq${ZPAQ_VERSION}.zip -d zpaq${ZPAQ_VERSION}
cd zpaq${ZPAQ_VERSION}
g++ -O3 -march=native -pthread -o zpaq zpaq.cpp libzpaq.cpp
cp zpaq /usr/local/bin/zpaq
chmod +x /usr/local/bin/zpaq
echo "zpaq v${ZPAQ_VERSION} 安装完成: $(zpaq --version 2>&1 | head -1)"

echo "==== [3/5] 编译安装 zpaqfranz v${ZPAQFRANZ_VERSION} ===="
cd /tmp
rm -rf zpaqfranz
git clone https://github.com/fcorbelli/zpaqfranz.git
cd zpaqfranz
# 编译（Makefile 默认带 JIT、HW SHA1/2、SFTP-L）
make -j$(nproc) CLI=1
cp zpaqfranz /usr/local/bin/zpaqfranz
chmod +x /usr/local/bin/zpaqfranz
echo "zpaqfranz 安装完成: $(zpaqfranz 2>&1 | head -1)"

echo "==== [4/5] 编译安装 zstd (最新版) ===="
cd /tmp
rm -rf zstd-src
ZSTD_VER="1.5.6"
wget -q https://github.com/facebook/zstd/releases/download/v${ZSTD_VER}/zstd-${ZSTD_VER}.tar.gz
tar xf zstd-${ZSTD_VER}.tar.gz
cd zstd-${ZSTD_VER}
make -j$(nproc) lib
make -j$(nproc) zstd
cp zstd /usr/local/bin/zstd
chmod +x /usr/local/bin/zstd
echo "zstd 安装完成: $(zstd --version)"

echo "==== [5/5] 创建工作目录 + 验证 ===="
mkdir -p ${WORK_DIR}

echo ""
echo "==== 环境验证 ===="
echo "CPU: $(nproc --all) 线程"
echo "内存: $(free -h | awk '/^Mem:/ {print $2}')"
echo ""
echo "工具路径:"
which zstd zpaq zpaqfranz sha256sum tar
echo ""
echo "工具版本:"
zstd --version
zpaq --version 2>&1 | head -1
zpaqfranz 2>&1 | head -1
echo ""
echo "==== 服务端环境准备完成 ===="
echo "工作目录: ${WORK_DIR}"
