import main

for r in main.app.routes:
    path = getattr(r, "path", "")
    if "/memory" in path or path == "/health":
        print(path, getattr(r, "methods", set()))
