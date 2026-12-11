"""Oyunun web sürümünü sunar (yz.oyunu_goster başlatır).

Godot'nun .wasm dosyası 32 MB; tarayıcı destekliyorsa sıkıştırılmış hali (index.wasm.gz, ~8 MB) gönderilir.
brain.json önbelleğe alınmaz, böylece yeni eğitilen ağ sayfa yenilenince hemen kullanılır.

kullanım: python sunucu.py <port> <klasör> [erişim kaydı]
"""
import functools
import http.server
import os
import sys

LOG = sys.argv[3] if len(sys.argv) > 3 else None


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".wasm": "application/wasm", ".pck": "application/octet-stream"}

    def send_head(self):
        path = self.translate_path(self.path)
        if path.endswith(".wasm") and "gzip" in self.headers.get("Accept-Encoding", "") and os.path.exists(path + ".gz"):
            f = open(path + ".gz", "rb")
            self.send_response(200)
            self.send_header("Content-Type", "application/wasm")
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
            self.end_headers()
            return f
        return super().send_head()

    def end_headers(self):
        if self.path.split("?")[0].endswith("brain.json"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if LOG:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(fmt % args + "\n")


if __name__ == "__main__":
    port, folder = int(sys.argv[1]), sys.argv[2]
    http.server.ThreadingHTTPServer(("", port), functools.partial(Handler, directory=folder)).serve_forever()
