import json
import urllib.request

req = urllib.request.Request("http://XXX.XX.XX.XX:9000/openapi.json")
resp = urllib.request.urlopen(req, timeout=10)
data = json.loads(resp.read())
for path in sorted(data.get("paths", {}).keys()):
    print(path)
