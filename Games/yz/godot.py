"""Godot tarafı: Godot'yu kurar, oyunun web sürümünü üretir ve Colab hücresinde gösterir."""
import contextlib
import gzip
import hashlib
import importlib.util
import io
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import warnings
import zipfile

SURUM = "4.8-stable"
INDIR = f"https://github.com/godotengine/godot/releases/download/{SURUM}"
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Games/ klasörü; her oyun burada bir klasör
GODOT = os.environ.get("YZ_GODOT", "/content/godot")
WEB = os.environ.get("YZ_WEB", "/content/oyun_web")
PORT = 8000


def kur():
    """Godot'yu ve eğitim kütüphanesini kurar (Colab'da yaklaşık 1 dakika)."""
    if not os.path.exists(GODOT):
        print("Godot indiriliyor (63 MB)...")
        zip_yolu = GODOT + ".zip"
        urllib.request.urlretrieve(f"{INDIR}/Godot_v{SURUM}_linux.x86_64.zip", zip_yolu)
        with zipfile.ZipFile(zip_yolu) as z:
            z.extract(f"Godot_v{SURUM}_linux.x86_64", os.path.dirname(GODOT))
        os.rename(os.path.join(os.path.dirname(GODOT), f"Godot_v{SURUM}_linux.x86_64"), GODOT)
        os.chmod(GODOT, 0o755)
        os.remove(zip_yolu)
    if not os.path.exists(os.path.join(_sablon_klasoru(), "web_nothreads_release.zip")):
        print("Godot web şablonu indiriliyor (1,3 GB'lık paketin içinden yalnızca 10 MB)...")
        _web_sablonu_indir()
    if importlib.util.find_spec("stable_baselines3") is None:
        print("Eğitim kütüphanesi kuruluyor...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "stable-baselines3"], check=True)
    # Colab'daki TensorFlow ve eski gym paketleri ilk içe aktarmada anlamsız uyarılar yazar; onları burada yutuyoruz.
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
    warnings.filterwarnings("ignore", category=DeprecationWarning, module="jupyter_client")
    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        import stable_baselines3.common.vec_env  # noqa: F401
    print("Kurulum tamam.")


def derle(oyun="Snake-Game"):
    """Oyunun web sürümünü üretir. Kodu değişmediyse önceki sürümü kullanır."""
    proje, hedef = os.path.join(KOK, oyun), os.path.join(WEB, oyun)
    imza = _imza(proje)
    imza_dosyasi = os.path.join(hedef, ".imza")
    if os.path.exists(imza_dosyasi) and open(imza_dosyasi).read() == imza:
        return hedef
    _kod_hatasi_var_mi(proje)
    os.makedirs(hedef, exist_ok=True)
    subprocess.run([GODOT, "--headless", "--path", proje, "--import"], capture_output=True)
    r = subprocess.run([GODOT, "--headless", "--path", proje, "--export-release", "Web", os.path.join(hedef, "index.html")],
                       capture_output=True, text=True)
    wasm = os.path.join(hedef, "index.wasm")
    if r.returncode != 0 or not os.path.exists(wasm):
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise RuntimeError("oyunun web sürümü üretilemedi")
    with open(wasm, "rb") as f, gzip.open(wasm + ".gz", "wb", compresslevel=6) as g:
        shutil.copyfileobj(f, g)
    if not os.path.exists(os.path.join(hedef, "brain.json")) and os.path.exists(os.path.join(proje, "brain.json")):
        shutil.copy(os.path.join(proje, "brain.json"), hedef)  # hazır yapay zekâ
    with open(imza_dosyasi, "w") as f:
        f.write(imza)
    return hedef


def oyunu_goster(oyun="Snake-Game", genislik=450, yukseklik=800):
    """Oyunu bu hücrenin içinde açar. Oyun senin tarayıcında çalışır; Colab yalnızca dosyaları sunar."""
    from IPython.display import Javascript, display

    derle(oyun)
    _sunucuyu_baslat()
    display(Javascript(f"""
    (async () => {{
      const f = document.createElement("iframe");
      f.src = new URL("{oyun}/index.html", await google.colab.kernel.proxyPort({PORT})).href;
      f.width = {int(genislik)};
      f.height = {int(yukseklik)};
      f.style.border = "0";
      f.allow = "autoplay; fullscreen; gamepad";
      document.body.appendChild(f);
    }})();
    """))


def _kod_hatasi_var_mi(proje):
    """GDScript dosyalarını derlemeden önce kontrol eder; hata varsa satırıyla gösterir."""
    for ad in sorted(os.listdir(proje)):
        if ad.endswith(".gd"):
            r = subprocess.run([GODOT, "--headless", "--path", proje, "--check-only", "--script", f"res://{ad}"],
                               capture_output=True, text=True)
            hatalar = [s for s in (r.stdout + r.stderr).splitlines() if "ERROR" in s or "at: " in s]
            if hatalar:
                raise RuntimeError(f"{ad} dosyasında hata var:\n" + "\n".join(hatalar[:10]))


def _imza(proje):
    h = hashlib.sha256()
    for ad in sorted(os.listdir(proje)):
        if ad.endswith((".gd", ".tscn", ".godot", ".cfg", ".json")) and os.path.isfile(os.path.join(proje, ad)):
            h.update(ad.encode())
            h.update(open(os.path.join(proje, ad), "rb").read())
    return h.hexdigest()


def _sunucuyu_baslat():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:
            return
    subprocess.Popen([sys.executable, os.path.join(os.path.dirname(__file__), "sunucu.py"), str(PORT), WEB],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)


def _sablon_klasoru():
    surum = SURUM.replace("-", ".")
    if sys.platform == "darwin":
        return os.path.expanduser(f"~/Library/Application Support/Godot/export_templates/{surum}")
    return os.path.expanduser(f"~/.local/share/godot/export_templates/{surum}")


class _Uzak(io.RawIOBase):
    """Uzaktaki dosyanın yalnızca okunan baytlarını indirir (HTTP Range)."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0"}))
        self.size = int(r.headers["Content-Range"].split("/")[1])

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = [off, self.pos + off, self.size + off][whence]
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size or len(b) == 0:
            return 0
        son = min(self.pos + len(b), self.size) - 1
        veri = urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{son}"})).read()
        b[:len(veri)] = veri
        self.pos += len(veri)
        return len(veri)


def _web_sablonu_indir():
    os.makedirs(_sablon_klasoru(), exist_ok=True)
    with zipfile.ZipFile(io.BufferedReader(_Uzak(f"{INDIR}/Godot_v{SURUM}_export_templates.tpz"), 1 << 20)) as z:
        with z.open("templates/web_nothreads_release.zip") as src, \
                open(os.path.join(_sablon_klasoru(), "web_nothreads_release.zip"), "wb") as dst:
            shutil.copyfileobj(src, dst)
