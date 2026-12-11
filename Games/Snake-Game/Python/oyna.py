"""Yılan: yapay zekâyı izle ya da kendin oyna.

    python oyna.py                          # hazır beyin oynar
    python oyna.py --beyin benim_beyin.pt   # senin eğittiğin beyin oynar

Düğmeler ya da tuşlar: Y yapay zekâ oynasın, B ben oynayayım, H hız (1x, 3x, 10x), Esc çıkış.
Sen oynarken oklar ya da WASD; beyaz halka yapay zekânın senin yerinde ne yapacağını gösterir.
"""
import argparse
import os

import pygame

from beyin import dusun, yukle
from ekran import Pencere
from yilan import G, Y, Yilan

TUSLAR = {pygame.K_UP: 0, pygame.K_w: 0, pygame.K_RIGHT: 1, pygame.K_d: 1,
          pygame.K_DOWN: 2, pygame.K_s: 2, pygame.K_LEFT: 3, pygame.K_a: 3}  # YONLER sırası

ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
ap.add_argument("--beyin", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "hazir_beyin.pt"))
ap.add_argument("--goruntu", help=argparse.SUPPRESS)  # README görseli: biraz oynatıp ekran görüntüsü al, çık
args = ap.parse_args()

beyin, beyin_adi = yukle(args.beyin)
agirliklar = [m.weight.detach().numpy() for m in beyin.politika if hasattr(m, "weight")]  # çizim için
pencere = Pencere()
saat = pygame.time.Clock()

mod, hiz, oyun_no, en_iyi = "yz", 1, 0, 0
oyun = sira = bekliyor = None
birikim = bitis = 0.0
degerler, secim = None, -1


def baslat(yeni_mod):
    global mod, oyun, sira, bekliyor, birikim, bitis, oyun_no
    mod = yeni_mod
    oyun = Yilan(aclik_siniri=G * Y if mod == "yz" else 0)
    if mod == "yz":
        oyun_no += 1
    sira, bekliyor, birikim, bitis = [], mod == "ben", 0.0, 0.0
    dusun_ve_goster()


def dusun_ve_goster():
    """Yapay zekâ şu anki duruma bakar; seçtiği hamle ve beynin içi ekranda gösterilir."""
    global degerler, secim
    degerler, secim = dusun(beyin, oyun.gozlem())
    return secim


def adim_at():
    global en_iyi
    hamle = dusun_ve_goster()
    if mod == "yz":
        oyun.adim(oyun.don(hamle))
    else:
        oyun.adim(sira.pop(0) if sira else oyun.yon)
    if not oyun.canli and mod == "ben":
        en_iyi = max(en_iyi, oyun.skor)


def yazilar():
    if mod == "yz":
        ust = [f"Oyun {oyun_no}", f"Skor {oyun.skor}", f"Kalan hamle {max(oyun.aclik_siniri - oyun.ac_adim, 0)}"]
        durum = f"Skor {oyun.skor}. Yeni oyun başlıyor..." if not oyun.canli else f"Yapay zekâ: {beyin_adi}"
    else:
        ust = ["Sen", f"Skor {oyun.skor}", f"En iyi {en_iyi}"]
        if not oyun.canli:
            durum = f"Oyun bitti: {oyun.skor}. Tekrar için bir tuşa bas."
        elif bekliyor:
            durum = "Başlamak için yön seç: oklar ya da WASD"
        else:
            durum = "Sen oynuyorsun. Halka, yapay zekânın senin yerinde ne yapacağını gösterir."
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
        elif olay.type == pygame.KEYDOWN:
            if olay.key in (pygame.K_y, pygame.K_b):
                baslat("yz" if olay.key == pygame.K_y else "ben")
            elif olay.key == pygame.K_h:
                hiz = {1: 3, 3: 10, 10: 1}[hiz]
            elif mod == "ben" and not oyun.canli:
                baslat("ben")
            elif mod == "ben" and olay.key in TUSLAR:
                son = sira[-1] if sira else oyun.yon
                yon = TUSLAR[olay.key]
                if yon != son and yon != (son + 2) % 4 and len(sira) < 3:
                    sira.append(yon)
                    bekliyor = False

    if oyun.canli and not bekliyor:
        birikim += dt
        periyot = 1 / 7 if mod == "ben" else 1 / (8 * hiz)
        while birikim >= periyot and oyun.canli:
            birikim -= periyot
            adim_at()
    elif not oyun.canli and mod == "yz":
        bitis += dt
        if bitis > 1.2:
            baslat("yz")

    ust, durum = yazilar()
    pencere.ciz(oyun, ust, durum, {"yz": "Yapay zekâ", "ben": "Ben oynayayım", "hiz": f"Hız {hiz}x"},
                agirliklar, degerler, secim)
    kare += 1
    if args.goruntu and kare >= 900:
        pygame.image.save(pencere.ekran, args.goruntu)
        calisiyor = False
pygame.quit()
