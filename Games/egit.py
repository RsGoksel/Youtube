"""Bilgisayarında eğitmek için (Colab'daki 4. hücrenin aynısı).

örnek (Mac): YZ_GODOT=~/Applications/Godot.app/Contents/MacOS/Godot python egit.py --adim 2000000 --cikti Snake-Game/brain.json
"""
import argparse

from stable_baselines3 import PPO

import yz

ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
ap.add_argument("--oyun", default="Snake-Game")
ap.add_argument("--adim", type=int, default=2_000_000)
ap.add_argument("--cikti", help="brain.json yolu (verilmezse oyunun web sürümünün yanına)")
ap.add_argument("--ad", help="oyunda görünecek ağ adı")
args = ap.parse_args()

ortam = yz.godot_ortami(args.oyun, oyun_sayisi=64)
model = PPO("MlpPolicy", ortam, n_steps=128, batch_size=2048, n_epochs=4, learning_rate=5e-4, gamma=0.97,
            ent_coef=0.01, policy_kwargs=dict(net_arch=[64, 64]), seed=1, device="cpu")
model.learn(args.adim, callback=yz.Ilerleme(args.adim))
yz.beyni_kaydet(model, args.oyun, args.cikti, args.ad)
ortam.close()
