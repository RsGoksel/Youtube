"""Oyun ekranı (pygame): solda tahta, sağda yapay zekânın canlı beyni.

Beyin çiziminde düğümün rengi o anki değeri (mavi düşük, kırmızı yüksek), çizginin parlaklığı o bağlantıdan geçen
sinyalin gücü (ağırlık x önceki düğümün değeri). Çıktıda beyaz halka, yapay zekânın seçtiği hamle.
"""
import numpy as np
import pygame

from yilan import G, GOZLEM_ADLARI, HAMLE_ADLARI, Y

BOYUT = (1280, 720)
ARKA = (11, 11, 14)
TAHTA = (0, 0, 0)
IZGARA = (51, 51, 58)
GOVDE = (79, 191, 63)
BAS = (143, 232, 106)
YEM = (229, 56, 59)
YAZI = (242, 242, 245)
SOLUK = (142, 142, 152)
DUGME = (29, 29, 35)
DUGME_UST = (42, 42, 51)
DUSUK, ORTA, YUKSEK = np.array((59, 75, 214)), np.array((138, 67, 176)), np.array((226, 80, 60))


def renk(t):
    """Mavi (0) -> mor -> kırmızı (1) renk skalası."""
    t = min(max(float(t), 0.0), 1.0)
    c = DUSUK + (ORTA - DUSUK) * t * 2 if t < 0.5 else ORTA + (YUKSEK - ORTA) * (t * 2 - 1)
    return tuple(int(v) for v in c)


class Pencere:
    def __init__(self):
        pygame.init()
        self.ekran = pygame.display.set_mode(BOYUT, pygame.SCALED | pygame.RESIZABLE)
        pygame.display.set_caption("Yılan: yapay zekâ")
        self.yazi = {b: pygame.font.Font(None, b) for b in (22, 25, 28, 30, 36)}
        self.tahta = pygame.Rect(50, 74, 560, 560)
        self.ag = pygame.Rect(660, 30, 600, 500)
        self.skala = pygame.Rect(720, 548, 480, 12)
        self.dugmeler = {ad: pygame.Rect(670 + i * 197, 622, 183, 70) for i, ad in enumerate(("yz", "ben", "hiz"))}

    def ciz(self, oyun, ust, durum, dugme_yazilari, agirliklar=None, degerler=None, secim=-1):
        """Bir kareyi çizer. ust: 3 bilgi yazısı; agirliklar/degerler/secim: beyin çizimi için (yoksa çizilmez)."""
        self.ekran.fill(ARKA)
        for i, metin in enumerate(ust):
            self._yaz(metin, 36, YAZI, (20 + i * 207 + 103, 40), "orta")
        self._tahtayi_ciz(oyun)
        self._yaz(durum, 22, SOLUK, (self.tahta.centerx, 660), "orta")
        if degerler is not None:
            self._beyni_ciz(agirliklar, degerler, secim)
        self._skalayi_ciz()
        fare = pygame.mouse.get_pos()
        for ad, kutu in self.dugmeler.items():
            pygame.draw.rect(self.ekran, DUGME_UST if kutu.collidepoint(fare) else DUGME, kutu, border_radius=14)
            self._yaz(dugme_yazilari[ad], 30, YAZI, kutu.center, "orta")
        pygame.display.flip()

    def tiklanan_dugme(self, nokta):
        return next((ad for ad, kutu in self.dugmeler.items() if kutu.collidepoint(nokta)), None)

    def _tahtayi_ciz(self, oyun):
        t, c = self.tahta, self.tahta.width / G
        pygame.draw.rect(self.ekran, TAHTA, t)
        for i in range(G + 1):
            pygame.draw.line(self.ekran, IZGARA, (t.x + i * c, t.y), (t.x + i * c, t.bottom))
        for i in range(Y + 1):
            pygame.draw.line(self.ekran, IZGARA, (t.x, t.y + i * c), (t.right, t.y + i * c))

        def kare(nokta, renk_):
            pygame.draw.rect(self.ekran, renk_, (t.x + nokta[0] * c + 2, t.y + nokta[1] * c + 2, c - 3, c - 3))

        kare(oyun.yem, YEM)
        for i, parca in reversed(list(enumerate(oyun.govde))):
            kare(parca, BAS if i == 0 else GOVDE)
        if not oyun.canli:
            karart = pygame.Surface(t.size, pygame.SRCALPHA)
            karart.fill((0, 0, 0, 140))
            self.ekran.blit(karart, t.topleft)

    def _beyni_ciz(self, agirliklar, degerler, secim):
        n, a = len(degerler), self.ag
        renk_degeri = []  # her düğüm için 0..1
        for k, v in enumerate(degerler):
            if k == n - 1:  # çıktı puanları -> olasılık (softmax)
                e = np.exp(v - v.max())
                renk_degeri.append(e / e.sum())
            elif k == 0:  # girdiler zaten 0 ya da 1
                renk_degeri.append(v)
            else:  # tanh: -1..1 -> 0..1
                renk_degeri.append((v + 1) / 2)
        yerler, yaricap = [], []
        for k, v in enumerate(degerler):
            aralik = min(a.height / len(v), 44)
            x = a.x + 165 + (a.width - 165 - 80) * k / (n - 1)
            ust = a.y + (a.height - aralik * len(v)) / 2 + aralik / 2
            yerler.append([(x, ust + i * aralik) for i in range(len(v))])
            yaricap.append(min(max(aralik * 0.32, 4), 11))

        cizgiler = []  # (parlaklık, başlangıç, bitiş); parlaklar en son çizilsin diye sıralanır
        for k, w in enumerate(agirliklar):
            sinyal = np.abs(w * degerler[k][None, :])  # w: (çıkış, giriş)
            for j in range(w.shape[0]):
                for i in range(w.shape[1]):
                    cizgiler.append((min(max(0.06 + sinyal[j, i] * 0.45, 0.06), 0.8), yerler[k][i], yerler[k + 1][j]))
        for parlaklik, p1, p2 in sorted(cizgiler, key=lambda c: c[0]):
            renk_ = tuple(int(ARKA[i] + (255 - ARKA[i]) * parlaklik) for i in range(3))
            pygame.draw.aaline(self.ekran, renk_, p1, p2)

        for k in range(n):
            for i, p in enumerate(yerler[k]):
                pygame.draw.circle(self.ekran, (0, 0, 0), p, yaricap[k] + 2)
                pygame.draw.circle(self.ekran, renk(renk_degeri[k][i]), p, yaricap[k])
        if secim >= 0:
            pygame.draw.circle(self.ekran, (255, 255, 255), yerler[-1][secim], yaricap[-1] + 6, 3)
        for ad, (x, y) in zip(GOZLEM_ADLARI, yerler[0]):
            self._yaz(ad, 25, YAZI, (x - 20, y), "sag")
        for ad, (x, y) in zip(HAMLE_ADLARI, yerler[-1]):
            self._yaz(ad, 28, YAZI, (x + 22, y), "sol")

    def _skalayi_ciz(self):
        s = self.skala
        for i in range(s.width):
            pygame.draw.line(self.ekran, renk(i / (s.width - 1)), (s.x + i, s.y), (s.x + i, s.bottom))
        self._yaz("Düşük", 25, YAZI, (s.x, s.bottom + 22), "sol")
        self._yaz("Yüksek", 25, YAZI, (s.right, s.bottom + 22), "sag")

    def _yaz(self, metin, boy, renk_, nokta, hiza):
        yuzey = self.yazi[boy].render(metin, True, renk_)
        kutu = yuzey.get_rect()
        if hiza == "orta":
            kutu.center = nokta
        elif hiza == "sag":
            kutu.midright = nokta
        else:
            kutu.midleft = nokta
        self.ekran.blit(yuzey, kutu)
