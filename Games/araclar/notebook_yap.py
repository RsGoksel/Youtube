"""Snake-Game'in Colab not defterini üretir: Games/Snake-Game/Snake-Game.ipynb

Not defterinde yalnızca yılanın kuralları (snake_game.gd) ve yapay zekâ kodu görünür; Godot tarafını
(ekran, web sürümü, eğitim köprüsü) Colab bu repodan çeker. Kuralları değiştirdikten sonra bunu yeniden çalıştır.

kullanım: python araclar/notebook_yap.py   (Games klasöründen)
"""
import ast
import json
import os

GAMES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "https://github.com/RsGoksel/Youtube"
OYUN = "Snake-Game"
CIKTI = os.path.join(GAMES, OYUN, f"{OYUN}.ipynb")


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


INTRO = f"""
# Yılan: yapay zekâ oynamayı kendi kendine öğreniyor

Godot'da yazılmış bir yılan oyunu ve onu oynamayı öğrenen küçük bir sinir ağı. Oyun bu sayfanın içinde açılır.

**Çalıştırmak için:** üstteki menüden **Çalışma zamanı → Tümünü çalıştır** (Runtime → Run all).
"Bu not defteri Google tarafından yazılmadı" uyarısı çıkarsa **Yine de çalıştır**'a bas. GPU gerekmez.

Burada yalnızca yılanın kuralları ve yapay zekâ var. Oyunun ekranı, web sürümü ve eğitim köprüsü
[{REPO.removeprefix("https://")}]({REPO}/tree/main/Games)'da.
"""

SETUP = f"""
# @title 1. Kurulum (yaklaşık 1 dakika)
!test -d Youtube || git clone -q --depth 1 {REPO}
import sys; sys.path.insert(0, "/content/Youtube/Games")
import yz
yz.kur()
"""

RULES_MD = """
## 2. Yılanın kuralları

Oyunun bütün mantığı aşağıdaki hücrede. Godot'nun dili GDScript, Python'a çok benzer.

- `step`: yılan bir adım ilerler. Yem yerse +1, ölürse −1 ödül alır.
- `observe`: yapay zekânın gördüğü 11 sayı.

Değiştirip **Tümünü çalıştır**'a basarsan oyun da eğitim de yeni kurallarla çalışır.
Gözlem sayısını değiştirirsen hazır yapay zekâ uymaz; önce 4. adımda yeniden eğit.
"""

PLAY = f"""
# @title 3. Oyna: hazır yapay zekâ oynuyor
# "Ben oynayayım" ile sen oyna: telefonda parmağını kaydır; bilgisayarda önce oyuna bir kez tıkla, sonra oklar ya da WASD.
genislik = 450  # @param {{type:"slider", min:300, max:1200, step:10}}
yukseklik = 800  # @param {{type:"slider", min:400, max:1400, step:10}}
yz.oyunu_goster("{OYUN}", genislik, yukseklik)
"""

EXPLAIN = """
## Yapay zekâ nasıl öğreniyor?

- **Gördüğü 11 sayı:** önünde, sağında, solunda engel var mı; hangi yöne gidiyor; yem ne tarafta.
- **Yapabildiği 3 şey:** düz git, sağa dön, sola dön.
- **Öğrenme:** oyun ekransız açılır, 64 yılan aynı anda oynar. Ağ (11 → 64 → 64 → 3) hangi hamlenin daha çok
  ödül getirdiğini deneyerek öğrenir (PPO, Stable-Baselines3). Bitince ağırlıklar oyunun okuduğu `brain.json`'a yazılır
  ve oyun yapay zekâyı senin tarayıcında çalıştırır.
"""

TRAIN = f"""
# @title 4. Kendi yapay zekânı eğit
adim = 1000000  # @param {{type:"slider", min:100000, max:3000000, step:100000}}

from stable_baselines3 import PPO

ortam = yz.godot_ortami("{OYUN}", oyun_sayisi=64)  # oyun ekransız açılır, 64 yılan aynı anda oynar
model = PPO("MlpPolicy", ortam,
            policy_kwargs=dict(net_arch=[64, 64]),  # ağ: 11 gözlem -> 64 -> 64 -> 3 hamle
            n_steps=128, batch_size=2048, n_epochs=4, learning_rate=5e-4, gamma=0.97, ent_coef=0.01, device="cpu")
model.learn(adim, callback=yz.Ilerleme(adim))  # deneyerek öğrenir, arada ortalama skoru yazar
yz.beyni_kaydet(model, "{OYUN}")  # ağırlıkları oyunun okuduğu brain.json'a yazar
ortam.close()
"""

WATCH = f"""
# @title 5. Senin yapay zekân oynuyor
# Oyunun altındaki yazı senin eğitiminin tarihini ve ortalama skorunu gösterir.
yz.oyunu_goster("{OYUN}", genislik, yukseklik)
"""

TINKER = """
## Kurcalamak istersen

- **Daha uzun eğit:** 4. adımdaki kaydırıcı.
- **Ödülleri değiştir:** 2. adımda `step`. Örneğin yeme yaklaşma ödülünü kaldır; öğrenme ne kadar yavaşlıyor?
- **Yapay zekâya daha fazlasını göster:** 2. adımda `observe` ve `OBS_SIZE`, sonra yeniden eğit.
- **Ağın boyu:** 4. adımda `net_arch`.
"""


def main():
    rules = open(os.path.join(GAMES, OYUN, "snake_game.gd"), encoding="utf-8").read().rstrip("\n")
    cells = [md(INTRO), code(SETUP), md(RULES_MD), code(f"%%writefile /content/Youtube/Games/{OYUN}/snake_game.gd\n{rules}"),
             code(PLAY), md(EXPLAIN), code(TRAIN), code(WATCH), md(TINKER)]
    for c in cells:  # Python hücreleri sözdizimi açısından geçerli mi ("!" kabuk satırları ve %%writefile hariç)
        src = "".join(c["source"])
        if c["cell_type"] == "code" and not src.startswith("%%"):
            ast.parse("\n".join("pass" if s.startswith("!") else s for s in src.splitlines()))
    nb = {"nbformat": 4, "nbformat_minor": 0,
          "metadata": {"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"},
                       "language_info": {"name": "python"}},
          "cells": cells}
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
    print(f"yazıldı: {os.path.relpath(CIKTI, GAMES)} ({os.path.getsize(CIKTI) // 1024} KB)")


if __name__ == "__main__":
    main()
