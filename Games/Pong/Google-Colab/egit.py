"""Bilgisayarında eğitmek için (Advanced not defterindeki eğitimin aynısı).

örnek (Mac): YZ_GODOT=~/Applications/Godot.app/Contents/MacOS/Godot python egit.py --adim 3000000 --hazir
"""
import argparse
import os

import numpy as np
import torch

import yz
from yz.ogren import Beyin, egit

ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
ap.add_argument("--oyun", default="Pong")
ap.add_argument("--adim", type=int, default=2_000_000)
ap.add_argument("--hazir", action="store_true", help="sonucu oyunun hazır ağı olarak godot/brain.json'a yaz")
ap.add_argument("--cikti", help="brain.json yolu (verilmezse oyunun web sürümünün yanına)")
args = ap.parse_args()

torch.manual_seed(1)
torch.set_num_threads(1)
ortam = yz.GodotOrtami(args.oyun, oyun_sayisi=64)
beyin = Beyin(ortam.gozlem_sayisi, hamle=ortam.hamle_sayisi)
sonuclar = egit(beyin, ortam, args.adim)
ortam.kapat()
yol, ad = args.cikti, None
if args.hazir:
    yol = os.path.join(yz.godot.proje_klasoru(args.oyun), "brain.json")
    ad = f"hazır ağ ({args.adim / 1e6:g} milyon adım, kazanma %{round(100 * np.mean(sonuclar[-200:]))})"
yz.beyni_kaydet(beyin.politika, args.oyun, args.adim, sonuclar, yol, ad)
