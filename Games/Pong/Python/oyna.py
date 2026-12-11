"""Pong: yapay zekâyı izle ya da ona karşı oyna.

    python oyna.py                          # hazır beyin sağda oynar, solda bot
    python oyna.py --beyin benim_beyin.pt   # senin eğittiğin beyin oynar

Düğmeler ya da tuşlar: Y yapay zekâ oynasın, B ben oynayayım, H hız (1x, 3x, 10x), Esc çıkış.
Sen oynarken soldaki raket senin: oklar ya da W / S; fareyle sürükleyerek de olur.
Beyaz halka, yapay zekânın o an seçtiği hamle.
"""
import argparse
import os

import pygame

from beyin import dusun, yukle
from ekran import Pencere
from pong import Pong

ADIM_SANIYE = 50  # saniyede kaç fizik adımı

ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
ap.add_argument("--beyin", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "hazir_beyin.pt"))
ap.add_argument("--goruntu", help=argparse.SUPPRESS)  # README görseli: biraz oynatıp ekran görüntüsü al, çık
args = ap.parse_args()

beyin, beyin_adi = yukle(args.beyin)
agirliklar = [m.weight.detach().numpy() for m in beyin.politika if hasattr(m, "weight")]  # çizim için
pencere = Pencere()
saat = pygame.time.Clock()

mod, hiz = "yz", 1
oyun = None
puanlar = [0, 0]  # bu oturumda yapay zekânın [kaybettiği, kazandığı] sayılar
bekle = birikim = 0.0
degerler, secim = None, -1
fare_y, tus_yukari, tus_asagi = None, False, False


def baslat(yeni_mod):
    global mod, oyun, puanlar, bekle, birikim, fare_y
    mod, oyun, puanlar, bekle, birikim, fare_y = yeni_mod, Pong(), [0, 0], 0.4, 0.0, None
    dusun_ve_goster()


def dusun_ve_goster():
    """Yapay zekâ şu anki duruma bakar; seçtiği hamle ve beynin içi ekranda gösterilir."""
    global degerler, secim
    degerler, secim = dusun(beyin, oyun.gozlem())
    return secim


def insan_hamlesi():
    if fare_y is not None:
        fark = fare_y - oyun.sol
        return 1 if abs(fark) < 4 else (2 if fark > 0 else 0)
    if tus_yukari != tus_asagi:
        return 0 if tus_yukari else 2
    return 1


def adim_at():
    global bekle
    oyun.adim(dusun_ve_goster(), insan_hamlesi() if mod == "ben" else None)
    if oyun.kacirdi or oyun.kazandi:
        puanlar[1 if oyun.kazandi else 0] += 1
        bekle = 0.7


def yazilar():
    toplam = sum(puanlar)
    ust = [f"{'Sen' if mod == 'ben' else 'Rakip'} {oyun.skor[0]}",
           f"Kazanma %{round(100 * puanlar[1] / toplam)}" if toplam else "Kazanma -",
           f"Yapay zekâ {oyun.skor[1]}"]
    durum = f"Yapay zekâ: {beyin_adi}" if mod == "yz" else "Sen soldasın: oklar, W / S ya da fareyle sürükle"
    return ust, durum


baslat("yz")
kare = 0
calisiyor = True
while calisiyor:
    dt = saat.tick(60) / 1000 if not args.goruntu else 1 / 60
    for olay in pygame.event.get():
        if olay.type == pygame.QUIT or (olay.type == pygame.KEYDOWN and olay.key == pygame.K_ESCAPE):
            calisiyor = False
        elif olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
            dugme = pencere.tiklanan_dugme(olay.pos)
            if dugme == "hiz":
                hiz = {1: 3, 3: 10, 10: 1}[hiz]
            elif dugme:
                baslat(dugme)
            elif mod == "ben":
                fare_y = pencere.saha_y(olay.pos)
        elif olay.type == pygame.MOUSEMOTION and olay.buttons[0] and mod == "ben":
            fare_y = pencere.saha_y(olay.pos)
        elif olay.type == pygame.MOUSEBUTTONUP and olay.button == 1:
            fare_y = None
        elif olay.type in (pygame.KEYDOWN, pygame.KEYUP):
            basili = olay.type == pygame.KEYDOWN
            if olay.key in (pygame.K_UP, pygame.K_w):
                tus_yukari, fare_y = basili, None
            elif olay.key in (pygame.K_DOWN, pygame.K_s):
                tus_asagi, fare_y = basili, None
            elif basili and olay.key in (pygame.K_y, pygame.K_b):
                baslat("yz" if olay.key == pygame.K_y else "ben")
            elif basili and olay.key == pygame.K_h:
                hiz = {1: 3, 3: 10, 10: 1}[hiz]

    if bekle > 0:  # sayıdan sonra kısa bekleme, sonra top yeniden atılır
        bekle -= dt
        if bekle <= 0:
            oyun.yeni_top()
            dusun_ve_goster()
    else:
        birikim += dt
        periyot = 1 / (ADIM_SANIYE * (hiz if mod == "yz" else 1))
        while birikim >= periyot and bekle <= 0:
            birikim -= periyot
            adim_at()

    ust, durum = yazilar()
    pencere.ciz(oyun, ust, durum, {"yz": "Yapay zekâ", "ben": "Ben oynayayım", "hiz": f"Hız {hiz}x"},
                agirliklar, degerler, secim, top_gorunur=bekle <= 0)
    kare += 1
    if args.goruntu and kare >= 420:
        pygame.image.save(pencere.ekran, args.goruntu)
        calisiyor = False
pygame.quit()
