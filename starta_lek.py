import http.server
import json
import os
import socket
import socketserver
import threading
import webbrowser
from pathlib import Path

PORT = 8000
ROOT_DIR = Path(__file__).resolve().parent
DATA_JS_PATH = ROOT_DIR / "data.js"


def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def load_data_js() -> dict:
    raw = DATA_JS_PATH.read_text(encoding="utf-8")
    prefix = "window.RAISE_DATA = "
    idx = raw.index(prefix) + len(prefix)
    json_str = raw[idx:].strip()
    if json_str.endswith(";"):
        json_str = json_str[:-1]
    return json.loads(json_str)


def save_curated_rounds(curated_rounds: list) -> None:
    data = load_data_js()
    data["curatedRounds"] = curated_rounds
    content = (
        "// Automatiskt genererad och sparad från RAISE-datasetet\n"
        "window.RAISE_DATA = "
        + json.dumps(data, ensure_ascii=False)
        + ";\n"
    )
    tmp_path = DATA_JS_PATH.with_suffix(".js.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(DATA_JS_PATH)


class QuizHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def end_headers(self):
        # Prevent TV browser from caching stale quiz data or HTML
        if self.path in ("/", "/index.html", "/kurera.html", "/data.js") or self.path.startswith("/data.js?"):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        super().end_headers()

    def do_POST(self):
        if self.path != "/api/save-curated":
            self.send_error(404, "Not Found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length).decode("utf-8")
            payload = json.loads(body)
            rounds = payload.get("curatedRounds")
            if not isinstance(rounds, list) or len(rounds) == 0:
                raise ValueError("Minst en fråga krävs.")
            save_curated_rounds(rounds)
            resp = json.dumps({"ok": True, "count": len(rounds)}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            print(f"  [Sparat] {len(rounds)} kurerade fragor sparade till data.js")
        except Exception as exc:
            resp = json.dumps({"ok": False, "error": str(exc)}).encode("utf-8")
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

    def log_message(self, format, *args):
        pass


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    os.chdir(ROOT_DIR)
    local_ip = get_local_ip()
    server = ThreadedHTTPServer(("0.0.0.0", PORT), QuizHandler)

    local_url = f"http://localhost:{PORT}"
    curator_url = f"http://localhost:{PORT}/kurera.html"
    tv_url = f"http://{local_ip}:{PORT}"

    print("=" * 66)
    print("  AKTA ELLER AI? - FAMILJEQUIZ AR IGANG!")
    print("=" * 66)
    print(f"  Spela pa datorn (HDMI):     {local_url}")
    print(f"  Kurera fragor pa datorn:    {curator_url}")
    print(f"  Spela i TV:ns webblasare:   {tv_url}")
    print("=" * 66)
    print("  Tips: Nar du sparar i Kurera laddar du bara om sidan pa TV:n.")
    print("  Stang detta fonster (eller tryck Ctrl+C) nar ni lekt klart.")
    print()

    threading.Timer(0.6, lambda: webbrowser.open(local_url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAvslutar servern...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
