#!/bin/bash
# 配置 Docker 使用阿里云镜像加速
mkdir -p /etc/docker
cat > /etc/docker/daemon.json << 'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me",
    "https://docker.m.daocloud.io"
  ]
}
EOF
systemctl restart docker
echo "Docker mirror configured"
docker info 2>/dev/null | grep -A5 "Registry Mirrors"
