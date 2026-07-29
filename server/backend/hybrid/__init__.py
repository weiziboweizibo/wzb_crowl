"""混合工具路由包

混合工具：客户端负责 IO（截图、文件读取、浏览器操作、键鼠执行），
服务器负责推理（UI-TARS 模型推理、文档解析）。

端点：
    POST /hybrid/ui_tars_infer    - UI-TARS 推理（截图 + 指令 → 动作文本）
    POST /hybrid/parse_document   - 文档解析（上传文件 → Markdown 文本）
"""
