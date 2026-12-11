"""Yapay zekâ tarafı: ödül, sinir ağı (beyin) ve öğrenme (PPO).

Advanced not defteri bu dosyadaki "hücre" bölümlerini olduğu gibi gösterir; Basic not defteri aynı kodu
yz.egit() ile görünmeden çalıştırır. Bölümleri değiştirirsen araclar/notebook_yap.py'yi yeniden çalıştır.
"""
# ── hücre: ice_aktar ──
import time

import numpy as np
import torch
from torch import nn

# ── hücre: odul ──
def odul(vurdu, kacirdi, kazandi, yaklasti):
    """Her adımda her raketin aldığı ödül. Girdiler 64 maçın bu adımdaki olayları (0 ya da 1; yaklaştı için -1 de olabilir)."""
    return 1.0 * kazandi - 1.0 * kacirdi + 0.1 * vurdu + 0.01 * yaklasti

# ── hücre: beyin ──
def ag(girdi, gizli, cikti):
    """Katmanları sırayla bağlar: girdi -> gizli katmanlar (her birinin ardından tanh) -> çıktı."""
    katmanlar, onceki = [], girdi
    for n in gizli:
        katmanlar += [nn.Linear(onceki, n), nn.Tanh()]
        onceki = n
    return nn.Sequential(*katmanlar, nn.Linear(onceki, cikti))


class Beyin(nn.Module):
    """Sinir ağı: 7 sayı görür, 3 hamleye puan verir; yüksek puanlı hamle daha olası seçilir.

    Oyunda ekranda çizilen ağ `politika`dır (7 -> 16 -> 8 -> 3). Yanındaki değer ağı "bu durumdan sonra toplam ne kadar
    ödül gelir?" diye tahmin eder; yalnızca öğrenirken kullanılır, oyuna gitmez.
    """

    def __init__(self, girdi=7, gizli=(16, 8), hamle=3):
        super().__init__()
        self.politika = ag(girdi, gizli, hamle)
        self.deger = ag(girdi, (64, 64), 1)

    def forward(self, gozlem):
        hamle_dagilimi = torch.distributions.Categorical(logits=self.politika(gozlem))
        return hamle_dagilimi, self.deger(gozlem).squeeze(-1)

# ── hücre: egit ──
def egit(beyin, ortam, adim, tur=128, devir=4, parca=2048, ogrenme_hizi=1e-3, gamma=0.99, lam=0.95, kirpma=0.2, merak=0.01):
    """PPO: oyna, hangi hamlenin beklenenden iyi gittiğini hesapla, ağı biraz o yöne it, tekrarla.

    gamma: gelecekteki ödüle verilen önem. merak: rastgele denemeye verilen pay (entropi).
    Döner: biten her sayının sonucu (1 kazandı, 0 kaybetti).
    """
    optimizer = torch.optim.Adam(beyin.parameters(), lr=ogrenme_hizi, eps=1e-5)
    gozlem = torch.as_tensor(ortam.sifirla())
    sonuclar, oynanan, rapor, baslangic = [], 0, adim // 20, time.time()
    while oynanan < adim:
        # 1) Oyna: `tur` adım boyunca bütün raketlerin gördüğünü, yaptığını ve aldığı ödülü kaydet.
        kayit = {"gozlem": [], "hamle": [], "logp": [], "deger": [], "odul": [], "bitti": []}
        for _ in range(tur):
            with torch.no_grad():
                dagilim, deger = beyin(gozlem)
                hamle = dagilim.sample()
            yeni_gozlem, olay, bitti, biten = ortam.adim(hamle.numpy())
            kayit["gozlem"].append(gozlem)
            kayit["hamle"].append(hamle)
            kayit["logp"].append(dagilim.log_prob(hamle))
            kayit["deger"].append(deger)
            kayit["odul"].append(torch.as_tensor(odul(**olay)))
            kayit["bitti"].append(torch.as_tensor(bitti))
            sonuclar += biten
            gozlem = torch.as_tensor(yeni_gozlem)
        oynanan += tur * ortam.oyun_sayisi
        k = {ad: torch.stack(liste) for ad, liste in kayit.items()}

        # 2) Avantaj: her hamle, değer ağının beklediğinden ne kadar iyi sonuç verdi? (GAE)
        with torch.no_grad():
            sonraki_deger = beyin(gozlem)[1]
        avantaj, a = torch.zeros_like(k["odul"]), 0
        for t in reversed(range(tur)):
            devam = 1 - k["bitti"][t]  # sayı bittiyse sonrası bu sayıya ait değil
            delta = k["odul"][t] + gamma * sonraki_deger * devam - k["deger"][t]
            a = delta + gamma * lam * devam * a
            avantaj[t], sonraki_deger = a, k["deger"][t]
        hedef_deger = avantaj + k["deger"]

        # 3) Öğren: avantajı yüksek hamleleri daha olası yap, ama tek seferde fazla değiştirme (kırpma).
        veri = [k["gozlem"].flatten(0, 1), k["hamle"].flatten(), k["logp"].flatten(), avantaj.flatten(), hedef_deger.flatten()]
        for _ in range(devir):
            for i in torch.randperm(len(veri[1])).split(parca):
                g, h, eski_logp, av, hedef = (x[i] for x in veri)
                dagilim, deger = beyin(g)
                oran = (dagilim.log_prob(h) - eski_logp).exp()
                av = (av - av.mean()) / (av.std() + 1e-8)
                politika_kaybi = -torch.min(oran * av, oran.clamp(1 - kirpma, 1 + kirpma) * av).mean()
                deger_kaybi = ((deger - hedef) ** 2).mean()
                kayip = politika_kaybi + 0.5 * deger_kaybi - merak * dagilim.entropy().mean()
                optimizer.zero_grad()
                kayip.backward()
                nn.utils.clip_grad_norm_(beyin.parameters(), 0.5)
                optimizer.step()

        if oynanan >= rapor and sonuclar:
            son = sonuclar[-200:]
            print(f"{oynanan:>9,} adım  kazanma oranı %{100 * np.mean(son):3.0f}  ({time.time() - baslangic:3.0f} sn)", flush=True)
            rapor += adim // 20
    return sonuclar
# ── son ──


def egit_ve_kaydet(oyun="Pong", adim=1_000_000, yol=None, ad=None):
    """Basic not defterinin tek satırlık eğitimi: ortamı aç, beyni eğit, oyuna yaz."""
    from .ortam import GodotOrtami, beyni_kaydet

    torch.set_num_threads(1)
    ortam = GodotOrtami(oyun, oyun_sayisi=64)
    beyin = Beyin(ortam.gozlem_sayisi, hamle=ortam.hamle_sayisi)
    sonuclar = egit(beyin, ortam, adim)
    ortam.kapat()
    beyni_kaydet(beyin.politika, oyun, adim, sonuclar, yol, ad)
    return sonuclar
