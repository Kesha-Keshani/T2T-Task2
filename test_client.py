"""
Simple test client for server.py — pure stdlib, no third-party libraries.
Run server.py first, then run this in a second terminal.
"""

import json
import urllib.request

URL = "http://localhost:8000/summarize"

sample_text = (
    "Artificial intelligence is rapidly changing how software gets built. "
    "Non-technical founders can now describe an idea in plain English and "
    "get a working prototype in hours instead of weeks. At the same time, "
    "enterprises are using AI to automate internal workflows that used to "
    "take engineering teams months to build."
)

payload = json.dumps({"text": sample_text}).encode("utf-8")
req = urllib.request.Request(
    URL,
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))
        print("Status:", response.status)
        print(json.dumps(result, indent=2))
except urllib.error.HTTPError as e:
    print("HTTP Error:", e.code, e.read().decode("utf-8"))
except urllib.error.URLError as e:
    print("Connection error — is server.py running?", e.reason)