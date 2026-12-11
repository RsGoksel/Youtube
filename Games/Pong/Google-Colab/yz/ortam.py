"""Oyun ile Python arasındaki köprü ve eğitilen ağın oyuna yazılması.

Godot oyunu ekransız (--headless) açılır, buradaki sunucuya bağlanır ve aynı anda N maç oynatır.
Mesaj biçimi oyun tarafındaki godot/trainer.gd dosyasının başında yazılı.
"""
import base64
import datetime
import json
import os
import socket
import struct
import subprocess

import numpy as np

from . import godot


class GodotOrtami:
    """Oyunu ekransız açar ve aynı anda `oyun_sayisi` maç oynatır. Her sayı bir bölümdür.

    sifirla()         -> gözlemler (oyun_sayisi x gozlem_sayisi)
    adim(hamleler)    -> gözlemler, olaylar (oyunun bildirdiği adlarla), bitti (sayı bitti mi),
                         biten sayıların sonucu (1 kazandı, 0 kaybetti)
    """

    def __init__(self, oyun="Pong", oyun_sayisi=64, tohum=1):
        sunucu = socket.socket()
        sunucu.bind(("127.0.0.1", 0))
        sunucu.listen(1)
        sunucu.settimeout(1)
        port = sunucu.getsockname()[1]
        self.godot = subprocess.Popen([godot.GODOT, "--headless", "--path", godot.proje_klasoru(oyun), "--",
                                       "--train", f"--port={port}", f"--n={oyun_sayisi}", f"--seed={tohum}"])
        for _ in range(120):
            try:
                self.sock, _ = sunucu.accept()
                break
            except socket.timeout:
                if self.godot.poll() is not None:
                    raise RuntimeError("Godot kapandı: oyunun kodunda hata olabilir")
        else:
            raise RuntimeError("Godot bağlanmadı")
        sunucu.close()
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.oyun_sayisi, self.gozlem_sayisi, self.hamle_sayisi, olay_sayisi = struct.unpack("<4i", self._al(16))
        uzunluk = struct.unpack("<i", self._al(4))[0]
        self.olay_adlari = self._al(uzunluk).decode("utf-8").split(",")
        assert len(self.olay_adlari) == olay_sayisi

    def sifirla(self):
        self.sock.sendall(b"\x00")
        return self._oku(np.float32, self.oyun_sayisi * self.gozlem_sayisi).reshape(self.oyun_sayisi, -1)

    def adim(self, hamleler):
        n = self.oyun_sayisi
        self.sock.sendall(b"\x01" + np.asarray(hamleler, dtype=np.uint8).tobytes())
        gozlem = self._oku(np.float32, n * self.gozlem_sayisi).reshape(n, -1)
        olaylar = self._oku(np.float32, n * len(self.olay_adlari)).reshape(n, -1)
        olay = {ad: olaylar[:, k].copy() for k, ad in enumerate(self.olay_adlari)}
        bitti = self._oku(np.uint8, n).astype(np.float32)
        sonuc = self._oku(np.int32, n)
        return gozlem, olay, bitti, sonuc[bitti > 0].tolist()

    def kapat(self):
        try:
            self.sock.sendall(b"\x02")
            self.sock.close()
        except OSError:
            pass
        self.godot.wait(timeout=10)

    def _al(self, boyut):
        veri = bytearray()
        while len(veri) < boyut:
            parca = self.sock.recv(boyut - len(veri))
            if not parca:
                raise ConnectionError("Godot bağlantıyı kapattı")
            veri += parca
        return bytes(veri)

    def _oku(self, tur, adet):
        return np.frombuffer(self._al(adet * np.dtype(tur).itemsize), tur).copy()


def beyni_kaydet(politika, oyun="Pong", adim=0, sonuclar=(), yol=None, ad=None):
    """Politika ağını (nn.Sequential: Linear, Tanh/ReLU, ...) oyunun okuduğu brain.json'a yazar.

    Varsayılan yer oyunun web sürümünün yanıdır; oyun sayfası yenilenince bu ağla oynar.
    """
    import torch

    yol = yol or os.path.join(godot.WEB, oyun, "brain.json")
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    katmanlar = []
    for m in politika:
        if isinstance(m, torch.nn.Linear):
            katmanlar.append({"shape": list(m.weight.shape), "w": _b64(m.weight), "b": _b64(m.bias), "act": "none"})
        elif isinstance(m, (torch.nn.Tanh, torch.nn.ReLU)):
            katmanlar[-1]["act"] = "tanh" if isinstance(m, torch.nn.Tanh) else "relu"
        else:
            raise ValueError(f"oyun bu katmanı çalıştıramaz: {m}")
    son = list(sonuclar)[-200:]
    adim_yazi = f"{adim:,}".replace(",", ".")
    ad = ad or f"{datetime.date.today():%d.%m.%Y} eğitimi, {adim_yazi} adım, kazanma %{round(100 * np.mean(son)) if son else 0}"
    with open(yol, "w", encoding="utf-8") as f:
        json.dump({"name": ad, "layers": katmanlar}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Kaydedildi: {ad}. Oyundaki ağ eğitilenle aynı hamleleri seçiyor: {_ayni_mi(politika, yol):.0%}")


def _b64(t):
    return base64.b64encode(np.ascontiguousarray(t.detach().cpu().numpy(), dtype="<f4").tobytes()).decode()


def _ayni_mi(politika, yol):
    import torch

    katmanlar = json.load(open(yol, encoding="utf-8"))["layers"]
    x = np.random.default_rng(0).random((2000, katmanlar[0]["shape"][1])).astype(np.float32)
    with torch.no_grad():
        beklenen = politika(torch.as_tensor(x)).argmax(1).numpy()
    for k in katmanlar:
        x = x @ np.frombuffer(base64.b64decode(k["w"]), "<f4").reshape(k["shape"]).T + np.frombuffer(base64.b64decode(k["b"]), "<f4")
        x = np.tanh(x) if k["act"] == "tanh" else np.maximum(x, 0) if k["act"] == "relu" else x
    return float(np.mean(x.argmax(1) == beklenen))
