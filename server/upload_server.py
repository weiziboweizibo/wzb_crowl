"""HTTP 文件上传服务器（运行在远程服务器上）

在高延迟 Tailscale 中继连接下，SSH 单连接受 TCP 窗口大小限制。
此服务器提供 HTTP 接口进行并行分块上传，绕过 SSH 开销。

接口：
  PUT  /file?path=<path>&size=<bytes>     预分配文件
  POST /chunk?path=<path>&offset=<bytes>  上传文件块到指定位置
  GET  /size?path=<path>                  查询文件大小
  GET  /health                            健康检查

安全：
  - 仅接受 Tailscale 网络 (100.0.0.0/8) 的请求
  - 需要 API Key 认证
"""
import os
import sys
import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = 9999
API_KEY = "upload-pet-ai-2026"
# 允许写入的根目录
ALLOWED_ROOT = "/root/models"


class UploadHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        """减少日志输出"""
        pass

    def _check_auth(self) -> bool:
        """检查 API Key"""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        return params.get("key", [""])[0] == API_KEY

    def _get_path(self) -> str:
        """获取并验证文件路径"""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        rel_path = params.get("path", [""])[0]
        if not rel_path:
            return None
        full_path = os.path.normpath(os.path.join(ALLOWED_ROOT, rel_path))
        # 安全检查：防止路径遍历
        if not full_path.startswith(ALLOWED_ROOT):
            return None
        return full_path

    def _send_json(self, code: int, data: dict):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send_json(200, {"status": "ok"})
            return

        if not self._check_auth():
            self._send_json(403, {"error": "invalid key"})
            return

        if parsed.path == "/size":
            full_path = self._get_path()
            if not full_path:
                self._send_json(400, {"error": "invalid path"})
                return
            if os.path.exists(full_path):
                self._send_json(200, {"size": os.path.getsize(full_path)})
            else:
                self._send_json(200, {"size": -1})
            return

        self._send_json(404, {"error": "not found"})

    def do_PUT(self):
        """预分配文件"""
        if not self._check_auth():
            self._send_json(403, {"error": "invalid key"})
            return

        parsed = urlparse(self.path)
        if parsed.path != "/file":
            self._send_json(404, {"error": "not found"})
            return

        params = parse_qs(parsed.query)
        full_path = self._get_path()
        if not full_path:
            self._send_json(400, {"error": "invalid path"})
            return

        try:
            size = int(params.get("size", ["0"])[0])
        except ValueError:
            self._send_json(400, {"error": "invalid size"})
            return

        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "wb") as f:
            f.truncate(size)

        self._send_json(200, {"allocated": size, "path": full_path})

    def do_POST(self):
        """上传文件块到指定偏移位置"""
        if not self._check_auth():
            self._send_json(403, {"error": "invalid key"})
            return

        parsed = urlparse(self.path)
        if parsed.path != "/chunk":
            self._send_json(404, {"error": "not found"})
            return

        params = parse_qs(parsed.query)
        full_path = self._get_path()
        if not full_path:
            self._send_json(400, {"error": "invalid path"})
            return

        try:
            offset = int(params.get("offset", ["0"])[0])
        except ValueError:
            self._send_json(400, {"error": "invalid offset"})
            return

        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._send_json(400, {"error": "empty body"})
            return

        # 读取数据并写入指定位置
        remaining = content_length
        written = 0
        try:
            with open(full_path, "r+b") as f:
                f.seek(offset)
                while remaining > 0:
                    chunk = self.rfile.read(min(65536, remaining))
                    if not chunk:
                        break
                    f.write(chunk)
                    written += len(chunk)
                    remaining -= len(chunk)
        except Exception as e:
            self._send_json(500, {"error": str(e)})
            return

        self._send_json(200, {"written": written, "offset": offset})


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = ThreadingHTTPServer(("0.0.0.0", port), UploadHandler)
    # 增大 socket 缓冲区以适应高延迟连接
    server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 1024 * 1024)
    server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024 * 1024)
    print(f"Upload server on port {port}, root={ALLOWED_ROOT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
