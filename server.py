"""
Task 2: Custom service wrapping a model — pure Python standard library only.

What this does:
  - Runs a tiny local HTTP server (http.server)
  - Exposes POST /summarize
  - Wraps an LLM API call (urllib.request) with a fixed prompt/persona
  - Returns clean JSON to the caller, with basic input validation and error handling

No third-party libraries. No pip install needed.
"""

import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

# -----------------------------------------------------------------------
# STEP 1: Config — plug in your own API key + endpoint.
# Works with any OpenAI-compatible chat completions API
# (OpenAI, Groq, Together, Fireworks, etc.)
# -----------------------------------------------------------------------
API_KEY = os.environ.get("MODEL_API_KEY", "YOUR_API_KEY_HERE")
API_URL = "https://api.groq.com/openai/v1/chat/completions"  # Groq (free, no card needed)
MODEL_NAME = "llama-3.3-70b-versatile"  # free-tier model on Groq


# -----------------------------------------------------------------------
# STEP 2: The "wrapping" logic — this is YOUR product layer.
# The model doesn't know it's a summarizer until we tell it, every time.
# -----------------------------------------------------------------------
def call_model(user_text: str) -> str:
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a summarizer. Summarize the user's text in "
                    "exactly 3 short bullet points. No preamble, no extra text."
                ),
            },
            {"role": "user", "content": user_text},
        ],
        "temperature": 0.3,
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) python-service/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Model API error {e.code}: {e.read().decode('utf-8')}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Could not reach model API: {e.reason}")


# -----------------------------------------------------------------------
# STEP 3: The server — receives requests, validates, calls the model,
# returns JSON. This is the "service" part of "wrapping a model".
# -----------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/summarize":
            self._send_json(404, {"error": "Not found. Use POST /summarize"})
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)

        # --- input validation (business logic YOU control) ---
        try:
            body = json.loads(raw_body or b"{}")
            text = body.get("text", "").strip()
            if not text:
                raise ValueError("Field 'text' is required and cannot be empty.")
            if len(text) > 20000:
                raise ValueError("Text too long (max 20,000 characters).")
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON body."})
            return
        except ValueError as e:
            self._send_json(400, {"error": str(e)})
            return

        # --- call the wrapped model ---
        try:
            summary = call_model(text)
            self._send_json(200, {"summary": summary})
        except RuntimeError as e:
            self._send_json(502, {"error": str(e)})

    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # quieter console output
        print(f"[server] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    port = 8000
    server = HTTPServer(("localhost", port), Handler)
    print(f"Service running: http://localhost:{port}/summarize")
    print("Set MODEL_API_KEY env var before running for real calls.")
    server.serve_forever()