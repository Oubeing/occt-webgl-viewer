"""
Local mirror proxy for storage.googleapis.com/webassembly/emscripten-releases-builds.

The upstream bucket gives ~100 KB/s per connection in this environment, which makes
emsdk downloads impractical. This proxy fetches each asset with N parallel HTTP range
requests (which scales almost linearly here), caches it on disk, and serves it to
emsdk through the EMSDK_MIRROR_URL mechanism.

Usage:
    python emsdk_mirror_proxy.py [--port 8099] [--threads 24] [--cache DIR]

Then:
    EMSDK_MIRROR_URL=http://127.0.0.1:8099/ EMSDK_KEEP_DOWNLOADS=1 python emsdk.py install 3.1.74
"""
import argparse
import http.server
import shutil
import os
import socketserver
import sys
import threading
import time
import urllib.request

UPSTREAM = "https://storage.googleapis.com/webassembly/emscripten-releases-builds/"

CACHE_DIR = ""
NB_THREADS = 24
LOCK = threading.Lock()


def http_head(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return int(resp.headers.get("Content-Length", "0")), resp.headers.get("Accept-Ranges", "")


def fetch_range(url, start, end, dst, attempt=0):
    req = urllib.request.Request(url, headers={"Range": "bytes=%d-%d" % (start, end)})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
        with open(dst, "wb") as f:
            f.write(data)
    except Exception as exc:  # noqa: BLE001
        if attempt < 6:
            time.sleep(1.5 * (attempt + 1))
            fetch_range(url, start, end, dst, attempt + 1)
        else:
            raise exc


def download_parallel(url, dst):
    size, _ = http_head(url)
    if size <= 0:
        raise RuntimeError("cannot determine size of " + url)
    tmp_dir = dst + ".parts"
    os.makedirs(tmp_dir, exist_ok=True)
    chunk = (size + NB_THREADS - 1) // NB_THREADS
    threads = []
    ranges = []
    for i in range(NB_THREADS):
        start = i * chunk
        end = min(size, start + chunk) - 1
        if start > end:
            break
        ranges.append((i, start, end))
    for i, start, end in ranges:
        t = threading.Thread(target=fetch_range, args=(url, start, end, os.path.join(tmp_dir, "%03d" % i)))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()

    with open(dst, "wb") as out:
        for i, _s, _e in ranges:
            with open(os.path.join(tmp_dir, "%03d" % i), "rb") as part:
                while True:
                    buf = part.read(1 << 20)
                    if not buf:
                        break
                    out.write(buf)
    try:
        shutil.rmtree(tmp_dir)
    except Exception:  # noqa: BLE001 - cleanup must never break the served response
        pass
    got = os.path.getsize(dst)
    if got != size:
        raise RuntimeError("size mismatch %d != %d" % (got, size))


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # keep console clean
        sys.stderr.write("[proxy] " + (fmt % args) + "\n")

    def _resolve(self):
        path = self.path.split("?", 1)[0].lstrip("/")
        local = os.path.join(CACHE_DIR, path.replace("/", os.sep))
        return path, local

    def do_GET(self):  # noqa: N802
        path, local = self._resolve()
        if not os.path.exists(local):
            with LOCK:
                if not os.path.exists(local):
                    url = UPSTREAM + path
                    print("[proxy] downloading %s" % url, flush=True)
                    t0 = time.time()
                    os.makedirs(os.path.dirname(local), exist_ok=True)
                    try:
                        download_parallel(url, local)
                    except Exception as exc:  # noqa: BLE001
                        print("[proxy] FAILED %s: %s" % (url, exc), flush=True)
                        self.send_error(502, "upstream download failed")
                        return
                    print("[proxy] done %s in %.1fs (%.1f MB)" % (
                        path, time.time() - t0, os.path.getsize(local) / 1e6), flush=True)
        size = os.path.getsize(local)
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(size))
        self.send_header("Accept-Ranges", "none")
        self.end_headers()
        with open(local, "rb") as f:
            while True:
                buf = f.read(1 << 20)
                if not buf:
                    break
                self.wfile.write(buf)

    def do_HEAD(self):  # noqa: N802
        _path, local = self._resolve()
        if os.path.exists(local):
            size = os.path.getsize(local)
            self.send_response(200)
            self.send_header("Content-Length", str(size))
            self.end_headers()
        else:
            self.send_error(404)


def main():
    global CACHE_DIR, NB_THREADS
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8099)
    ap.add_argument("--threads", type=int, default=24)
    ap.add_argument("--cache", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "mirror_cache"))
    args = ap.parse_args()
    CACHE_DIR = args.cache
    NB_THREADS = args.threads
    os.makedirs(CACHE_DIR, exist_ok=True)

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", args.port), Handler) as srv:
        print("[proxy] listening on http://127.0.0.1:%d/  cache=%s threads=%d" % (args.port, CACHE_DIR, NB_THREADS), flush=True)
        srv.serve_forever()


if __name__ == "__main__":
    main()
