import base64
import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError

from gateway import ANIMALS, MODELS, GenerationError, generate
from stamps import archive, compose, png

ROOT = Path(__file__).parent
HOST = "127.0.0.1:8765"


def render(target, api_key):
    if not isinstance(target, list) or len(target) != 4:
        raise ValueError("生成対象が不正です")
    text, model, variant, animal = target
    if (not isinstance(text, str) or not text.strip()
            or not isinstance(model, str) or model not in MODELS
            or type(variant) is not int or not 1 <= variant <= 4 or animal not in ANIMALS):
        raise ValueError("生成対象が不正です")
    phrase = text.replace(r"\n", "")
    if not phrase.strip():
        raise ValueError("フレーズを入力してください")
    art = generate(phrase, model, variant, animal, api_key)
    stamp, tab = compose(art, text)
    return {name: base64.b64encode(png(image)).decode()
            for name, image in (("stamp", stamp), ("tab", tab))}


MAX_PARALLEL = 12
pool = ThreadPoolExecutor(max_workers=MAX_PARALLEL)


def outcome(target, api_key):
    try:
        return render(target, api_key)
    except HTTPError as error:
        message = f"Gateway HTTP {error.code}"
    except GenerationError as error:
        message = str(error)
    except TimeoutError:
        message = "画像生成がタイムアウトしました"
    except OSError:
        message = "画像生成サービスとの通信に失敗しました"
    except ValueError:
        message = "生成条件または文字の長さを確認してください"
    model = target[1] if isinstance(target, list) and len(target) > 1 else None
    logging.warning("generate model=%s error=%s", model if model in list(MODELS) else "unknown", message)
    return {"error": message}


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send_error(403)
        if self.path == "/":
            return self.reply((ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/vault.mjs":
            return self.reply((ROOT / "vault.mjs").read_bytes(), "text/javascript")
        if self.path == "/options":
            return self.reply(json.dumps(dict(models=MODELS, animals=ANIMALS, parallel=MAX_PARALLEL)).encode())
        self.send_error(404)

    def stream_batch(self, targets, api_key):
        if not isinstance(targets, list) or not 1 <= len(targets) <= MAX_PARALLEL:
            return self.send_error(400)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        pending = {pool.submit(outcome, target, api_key): i for i, target in enumerate(targets)}
        try:
            for future in as_completed(pending):
                item = dict(index=pending[future], **future.result())
                self.wfile.write((json.dumps(item) + "\n").encode())
        except (BrokenPipeError, ConnectionResetError):
            for future in pending:
                future.cancel()

    def do_POST(self):
        if self.headers.get("Host") != HOST or self.headers.get("Origin") != "http://" + HOST:
            return self.send_error(403)
        try:
            values = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path in ("/generate", "/batch"):
                scheme, _, api_key = self.headers.get("Authorization", "").partition(" ")
                if scheme != "Bearer" or not api_key or not api_key.isascii() or not api_key.isprintable() or " " in api_key:
                    return self.send_error(401)
                if self.path == "/batch":
                    return self.stream_batch(values, api_key)
                result = outcome(values, api_key)
                if "error" in result:
                    return self.reply(result["error"].encode(), "text/plain; charset=utf-8", 422)
                return self.reply(json.dumps(result).encode())
            if self.path == "/zip":
                return self.reply(archive(values), "application/zip")
            self.send_error(404)
        except HTTPError as error:
            self.reply(f"Gateway HTTP {error.code}".encode(), "text/plain", 502)
        except (KeyError, IndexError, ValueError, TypeError, OSError):
            self.reply("画像処理または通信に失敗しました".encode(), "text/plain; charset=utf-8", 422)


if __name__ == "__main__":
    print("http://" + HOST, flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
