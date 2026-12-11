"""Yapay zekâyı eğitir ve beynini dosyaya kaydeder.

    python egit.py                    # 1 milyon adım, benim_beyin.pt
    python egit.py --adim 3000000     # daha uzun eğitim, daha iyi oyun
    python oyna.py --beyin benim_beyin.pt
"""
import argparse
import datetime

import numpy as np
import torch

from beyin import Beyin, egit, kaydet
from yilan import Ortam

ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
ap.add_argument("--adim", type=int, default=1_000_000, help="toplam eğitim adımı (64 oyunun adımları toplamı)")
ap.add_argument("--cikti", default="benim_beyin.pt", help="beynin kaydedileceği dosya")
ap.add_argument("--tohum", type=int, default=1, help="rastgelelik tohumu")
ap.add_argument("--hazir", action="store_true", help="sonucu oyunun hazır beyni yap (hazir_beyin.pt)")
args = ap.parse_args()

torch.manual_seed(args.tohum)
torch.set_num_threads(1)  # küçük ağ: tek çekirdek daha hızlı
ortam = Ortam(oyun_sayisi=64, tohum=args.tohum)
beyin = Beyin(ortam.gozlem_sayisi, hamle=ortam.hamle_sayisi)
skorlar = egit(beyin, ortam, args.adim)

ortalama = np.mean(skorlar[-100:])
adim_yazi = f"{args.adim:,}".replace(",", ".")
if args.hazir:
    args.cikti = "hazir_beyin.pt"
    ad = f"hazır beyin ({args.adim / 1e6:g} milyon adım, ortalama skor {ortalama:.1f})"
else:
    ad = f"{datetime.date.today():%d.%m.%Y} eğitimi, {adim_yazi} adım, ortalama skor {ortalama:.1f}"
kaydet(beyin, args.cikti, ad)
print(f"Kaydedildi: {args.cikti} ({ad})")
print(f"İzlemek için: python oyna.py --beyin {args.cikti}")
