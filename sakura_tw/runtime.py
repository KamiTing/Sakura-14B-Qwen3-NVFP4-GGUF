"""Local llama-server processes and translation API."""
import contextlib
import http.client
import json
import secrets
import socket
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .convert import Converter, PROMPT

HOST = "127.0.0.1"


class Backend:
    def __init__(self):
        with socket.socket() as sock:
            sock.bind((HOST, 0))
            self.port = sock.getsockname()[1]
        self.key = secrets.token_hex(24)

    def call(self, path, body=None):
        conn = http.client.HTTPConnection(HOST, self.port, timeout=900)
        try:
            conn.request("GET" if body is None else "POST", path,
                         json.dumps(body).encode() if body is not None else None,
                         {"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
            reply = conn.getresponse()
            if reply.status != 200:
                raise RuntimeError(f"llama-server {path} HTTP {reply.status}")
            return json.load(reply)
        finally:
            conn.close()

    @contextlib.contextmanager
    def run(self, exe, model, layers, alias):
        cmd = [str(exe), "-m", str(model), "--host", HOST, "--port", str(self.port),
               "--api-key", self.key, "--alias", alias, "-c", "4096", "-np", "1",
               "-ngl", str(layers), "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0"]
        proc = subprocess.Popen(cmd)
        try:
            for _ in range(360):
                if proc.poll() is not None:
                    raise RuntimeError(f"{alias} stopped during startup")
                try:
                    if self.call("/health").get("status") == "ok":
                        break
                except (OSError, RuntimeError):
                    pass
                time.sleep(0.5)
            else:
                raise TimeoutError(f"{alias} startup timeout")
            yield self
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(8)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

    def breeze(self, text):
        reply = self.call("/v1/chat/completions", dict(
            model="breeze2", temperature=0, max_tokens=2048, stream=False,
            messages=[dict(role="system", content=PROMPT), dict(role="user", content=text)]))
        item = reply["choices"][0]
        if item["finish_reason"] != "stop" or reply.get("truncated"):
            raise ValueError("Breeze2 truncated its response")
        return item["message"]["content"]


def translate(backend, convert, text):
    if not isinstance(text, str) or not text.strip() or "<|im_" in text:
        raise ValueError("Expected plain Japanese text")
    prompt = ("<|im_start|>user\n将下面的日文文本翻译成中文：" + text
              + "<|im_end|>\n<|im_start|>assistant\n")
    reply = backend.call("/completion", dict(prompt=prompt, n_predict=2048, temperature=0,
                         stop=["<|im_end|>", "<|im_start|>"], stream=False))
    raw = reply["content"].strip()
    if not raw or reply.get("truncated") or reply.get("stopped_limit") or reply.get("stop_type") in ("limit", "length"):
        raise ValueError("Sakura empty or truncated. Use a shorter passage.")
    return {"text": convert(raw), "draft": raw}


def dispatch(backend, convert, path, data):
    if path == "/translate":
        return translate(backend, convert, data.get("text"))
    if path == "/convert":
        return {"text": convert(data.get("text"))}
    if path not in ("/completion", "/v1/chat/completions", "/v1/completions", "/tokenize"):
        raise ValueError("Unsupported endpoint")
    if any(data.get(k) for k in ("stream", "tools", "logprobs", "n_probs", "json_schema", "response_format")):
        raise ValueError("Only non-streaming plain text is supported")
    if "messages" in data and any(not isinstance(m.get("content"), str) for m in data["messages"]):
        raise ValueError("Text messages only")
    reply = backend.call(path, data)
    if path == "/completion":
        reply["content"] = convert(reply["content"])
    elif path.startswith("/v1/"):
        for choice in reply["choices"]:
            if "message" in choice:
                message = choice["message"]
                message["content"] = convert(message["content"])
            else:
                choice["text"] = convert(choice["text"])
    return reply


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, result):
        body = json.dumps(result, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path not in ("/health", "/v1/models"):
            return self.send_json(404, {"error": "Unknown endpoint"})
        try:
            if self.server.secondary and self.path == "/health":
                self.server.secondary.call("/health")
            self.send_json(200, self.server.primary.call(self.path))
        except Exception:
            self.send_json(503, {"error": "Backend unavailable"})

    def do_POST(self):
        if self.headers.get_content_type() != "application/json" or self.headers.get("Origin"):
            return self.send_json(403, {"error": "Local JSON clients only"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 1_048_576:
                raise ValueError("Expected JSON up to 1 MiB")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected JSON object")
            result = dispatch(self.server.primary, self.server.converter.convert, self.path, data)
            if self.path in ("/translate", "/convert"):
                result["review"] = self.server.converter.review(result["text"])
        except ValueError as exc:
            return self.send_json(422, {"error": str(exc)})
        except Exception:
            return self.send_json(502, {"error": "Backend failed or returned unsupported data"})
        self.send_json(200, result)


def serve(args, bundle, terms):
    layers = args.layers if args.layers is not None else (24 if args.breeze else 99)
    with ThreadingHTTPServer((HOST, args.port), Handler) as httpd, contextlib.ExitStack() as stack:
        httpd.primary = stack.enter_context(Backend().run(args.server, args.model, layers, "sakura-tw"))
        httpd.secondary = None
        if args.breeze:
            httpd.secondary = stack.enter_context(Backend().run(args.server, args.breeze, args.breeze_layers, "breeze2"))
        httpd.converter = Converter(bundle, terms, httpd.secondary.breeze if httpd.secondary else None)
        mode = "D" if args.breeze else "s2tw"
        print(f"Ready http://{HOST}:{args.port} ({mode}). Ctrl+C to stop.", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
