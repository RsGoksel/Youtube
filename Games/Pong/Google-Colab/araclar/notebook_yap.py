"""Pong'un iki Colab not defterini üretir: Basic/ (kod görünmez) ve Advanced/ (yapay zekâ kodu görünür).

Advanced'deki Python kodu yz/ogren.py'nin "hücre" bölümlerinden alınır; Basic aynı kodu yz.egit() ile çalıştırır.
Bu yüzden ikisi hep aynı yapay zekâyı eğitir. ogren.py'yi değiştirdikten sonra bunu yeniden çalıştır.

kullanım: python araclar/notebook_yap.py   (Google-Colab klasöründen)
"""
import ast
import json
import os
import re

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Pong/Google-Colab
REPO = "https://github.com/RsGoksel/Youtube"
OYUN = "Pong"
YOL = f"Games/{OYUN}/Google-Colab"  # repodaki yer
COLAB = f"https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/{YOL}"

KURULUM = f"""!git -C Youtube pull -q 2>/dev/null || git clone -q --depth 1 {REPO}
import sys; sys.path.insert(0, "/content/Youtube/{YOL}")
import yz
yz.kur()"""

BOYUT = """genislik = 1000  # @param {type:"slider", min:300, max:1600, step:10}
yukseklik = 560  # @param {type:"slider", min:300, max:1400, step:10}"""

ADIM = 'adim = 1000000  # @param {type:"slider", min:100000, max:3000000, step:100000}'

# Oyun ekranının numaralı görseli ve açıklaması (görsel repoda: Pong/Google-Colab/gorseller/ekran.jpg)
EKRAN = f"""
<img src="https://raw.githubusercontent.com/RsGoksel/Youtube/main/{YOL}/gorseller/ekran.jpg" width="480" alt="Oyun ekranı">

| | Ekranda ne var? |
|:-:|---|
| **1** | Skorlar ve yapay zekânın bu oturumdaki kazanma oranı |
| **2** | Saha: solda rakip (bot ya da sen), sağda mavi raketiyle yapay zekâ |
| **3** | Yapay zekânın gördüğü 7 sayı: topun yeri ve hızı, iki raketin yeri, topla kendi raketi arasındaki fark |
| **4** | Gizli katmanlar (16 ve 8 nöron). Çizgiler bağlantılar; ne kadar parlaksa o kadar güçlü sinyal geçiyor |
| **5** | Karar: yukarı, dur, aşağı. Beyaz halka yapay zekânın seçtiği hamle |
| **6** | Renkler: mavi düşük, kırmızı yüksek |
| **7** | Yapay zekâ oynasın, sen oyna, hız (1x, 3x, 10x) |
| **8** | Şu an hangi yapay zekâ oynuyor: hazır olan ya da senin eğittiğin |
"""


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text, gizli=False):
    meta = {"cellView": "form"} if gizli else {}
    return {"cell_type": "code", "execution_count": None, "metadata": meta, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


def bolumler():
    """yz/ogren.py'deki '# ── hücre: ad ──' bölümleri."""
    text = open(os.path.join(KOK, "yz", "ogren.py"), encoding="utf-8").read()
    parts = re.split(r"^# ── (?:hücre: )?(\w+) ──\n", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip("\n") for i in range(1, len(parts) - 1, 2)}


def basic():
    return [
        md(f"""
# Pong: yapay zekâ oynamayı öğreniyor

1. **Oyunu aç:** hazır yapay zekâ sağdaki mavi raketi oynar, yanında beyni canlı çizilir.
   **Ben oynayayım**'a basıp ona karşı oyna: soldaki raket senin.
2. **Kendi yapay zekânı eğit:** yaklaşık 1 dakika; sonra senin eğittiğin yapay zekâ oynar.
{EKRAN}
Boyutu 1. hücredeki kaydırıcılarla ayarla: pencere genişse beyin sağda, dikse altta. Hücrenin solundaki ▶ düğmesine bas. "Google tarafından yazılmadı" uyarısında **Yine de çalıştır** de.
Bilgisayarda oklar ya da W / S ile, telefonda parmağınla sürükleyerek oynarsın.
Sayfayı yenilersen oyun kaybolur; 1. hücreyi yeniden çalıştırman yeter. Değişikliklerini saklamak için: **Dosya → Drive'a kopya kaydet**.
Kodu görmek istersen: [Advanced sürüm]({COLAB}/Advanced/{OYUN}-Advanced.ipynb)
"""),
        code(f"""
# @title 1. Oyunu aç (ilk seferde yaklaşık 1 dakika)
{BOYUT}
{KURULUM}
yz.oyunu_goster("{OYUN}", genislik, yukseklik)
""", gizli=True),
        code(f"""
# @title 2. Kendi yapay zekânı eğit ve oynat
{ADIM}
yz.egit("{OYUN}", adim)
yz.oyunu_goster("{OYUN}", genislik, yukseklik)
""", gizli=True),
    ]


def advanced():
    b = bolumler()
    return [
        md(f"""
# Pong: yapay zekâ oynamayı öğreniyor (Advanced)

Oyunun kendisi (Godot) ve kurulum gizli. Burada yalnızca yapay zekâ var, hepsi Python ve PyTorch:
ne gördüğü, neyle ödüllendirildiği, beyni ve nasıl öğrendiği.
{EKRAN}
**Çalıştırmak için:** **Çalışma zamanı → Tümünü çalıştır**. "Google tarafından yazılmadı" uyarısında **Yine de çalıştır** de.
Sayfayı yenilersen oyun kaybolur; 1. hücreyi yeniden çalıştırman yeter. Değişikliklerini saklamak için: **Dosya → Drive'a kopya kaydet**.
Yalnızca oynamak istersen: [Basic sürüm]({COLAB}/Basic/{OYUN}-Basic.ipynb)
"""),
        code(f"""
# @title 1. Kurulum ve oyun (hazır yapay zekâ oynuyor)
{BOYUT}
{KURULUM}
yz.oyunu_goster("{OYUN}", genislik, yukseklik)
""", gizli=True),
        md("""
## 2. Ortam: yapay zekâ oyunu nasıl görüyor?

Oyun ekransız açılır ve 64 maç aynı anda oynanır. Yapay zekâ sağdaki raketi oynar, soldakini basit bir bot.
Her adımda 7 sayı görür (hepsi 0 ile 1 arasında):

| Sayı | Anlamı |
|---|---|
| 0, 1 | Topun yeri: soldan sağa (x), yukarıdan aşağı (y) |
| 2, 3 | Topun hızı: yatay ve dikey (0,5 duruyor demek) |
| 4, 5 | Kendi raketinin ve rakibin raketinin yüksekliği |
| 6 | Topla kendi raketi arasındaki dikey fark |

Yapabildiği 3 şey: **0** yukarı, **1** dur, **2** aşağı. Her sayı bir bölümdür.
Her adımdan sonra oyun olanları bildirir: topa **vurdu** mu, sayıyı **kaçırdı** mı, **kazandı** mı,
top gelirken raketi topun hizasına **yaklaştı** mı (1) uzaklaştı mı (−1).
"""),
        code(f"""
ortam = yz.GodotOrtami("{OYUN}", oyun_sayisi=64)
gozlem = ortam.sifirla()
print("gözlem:", gozlem.shape, " ilk maçta gördüğü:", gozlem[0].round(2))
"""),
        md("""
## 3. Ödül: yapay zekâya neyin iyi olduğunu söyleyen tek şey

Yapay zekâ kuralları bilmez; yalnızca bu sayıyı büyütmeye çalışır. Değiştirirsen davranışı da değişir.
"""),
        code(b["odul"]),
        md("""
## 4. Beyin: sinir ağı

7 sayı girer, 3 hamlenin puanı çıkar: 7 → 16 → 8 → 3. Oyunun yanında çizilen ağ budur: düğümlerin rengi o anki
değerleri, çizgilerin parlaklığı bağlantıdan geçen sinyali gösterir.
"""),
        code(b["ice_aktar"] + "\n\n\n" + b["beyin"]),
        md("""
## 5. Öğrenme: PPO

Her turda 64 maç 128 adım oynanır. Sonra her hamle için "beklenenden iyi mi gitti?" hesaplanır ve ağ,
iyi giden hamleleri biraz daha olası yapacak şekilde güncellenir. Bu, binlerce kez tekrar eder.
"""),
        code(b["egit"]),
        code(f"""
# @title 6. Eğit
{ADIM}
beyin = Beyin(ortam.gozlem_sayisi, hamle=ortam.hamle_sayisi)
sonuclar = egit(beyin, ortam, adim)
yz.beyni_kaydet(beyin.politika, "{OYUN}", adim, sonuclar)  # ağırlıkları oyunun okuduğu dosyaya yazar
"""),
        code(f"""
# @title 7. Senin yapay zekân oynuyor
yz.oyunu_goster("{OYUN}", genislik, yukseklik)
""", gizli=True),
        md("""
## Kurcalamak istersen

- **Ödül:** yaklaşma ödülünü sil (`0.01 * yaklasti`). Öğrenme ne kadar yavaşlıyor?
  Vuruş ödülünü büyütürsen (`0.1 * vurdu`) kazanmaktan çok uzun ralli oynamayı mı öğreniyor?
- **Beyin:** `gizli=(16, 8)` yerine `(32, 16)` ya da `(8,)` dene; oyundaki çizim ağın yeni boyuna uyar.
- **Öğrenme:** `ogrenme_hizi`, `gamma` (geleceğe verilen önem), `merak` (rastgele deneme payı).

Değiştirdiğin hücreyi ve 6, 7. hücreleri yeniden çalıştır.
"""),
    ]


def yaz(cells, yol):
    for c in cells:  # Python hücreleri sözdizimi açısından geçerli mi ("!" kabuk satırları hariç)
        if c["cell_type"] == "code":
            ast.parse("\n".join("pass" if s.startswith("!") else s for s in "".join(c["source"]).splitlines()))
    nb = {"nbformat": 4, "nbformat_minor": 0,
          "metadata": {"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"},
                       "language_info": {"name": "python"}},
          "cells": cells}
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
    print(f"yazıldı: {os.path.relpath(yol, KOK)} ({os.path.getsize(yol) // 1024} KB, {len(cells)} hücre)")


if __name__ == "__main__":
    yaz(basic(), os.path.join(KOK, "Basic", f"{OYUN}-Basic.ipynb"))
    yaz(advanced(), os.path.join(KOK, "Advanced", f"{OYUN}-Advanced.ipynb"))
