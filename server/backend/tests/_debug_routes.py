import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import app

from fastapi.testclient import TestClient

print("Routes:")
for r in app.routes:
    print(type(r).__name__, getattr(r, "path", "N/A"), getattr(r, "name", "N/A"))

print("\nTrying /hybrid/parse_document with TestClient...")
with TestClient(app) as c:
    resp = c.post("/hybrid/parse_document", headers={"X-API-Key": "password"})
    print(resp.status_code, resp.text[:200])
