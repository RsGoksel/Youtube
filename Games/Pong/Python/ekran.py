"""Oyun ekranı (pygame): solda Pong, sağında yapay zekânın canlı beyni (pencere dikse beyin altta).

Beyin çiziminde düğümün rengi o anki değeri (mavi düşük, kırmızı yüksek), çizginin parlaklığı o bağlantıdan geçen
sinyalin gücü (ağırlık x önceki düğümün değeri). Çıktıda beyaz halka, yapay zekânın seçtiği hamle.
Her şey 1280x720'lik (geniş pencere) ya da 720x1280'lik (dik pencere) bir tasarıma çizilir ve pencereye sığdırılır.
"""
import numpy as np
import pygame

from pong import BOY, EN, GOZLEM_ADLARI, HAMLE_ADLARI, RAKET, SAG_X, SOL_X, TOP

YATAY, DIKEY = (1280, 720), (720, 1280)  # tasarımlar: geniş pencere, dik pencere
ARKA = (11, 11, 14)
SAHA = (0, 0, 0)
CIZGI = (51, 51, 58)
TOP_RENK = (242, 242, 245)
YZ_RENK = (91, 140, 255)  # yapay zekânın raketi
RAKIP_RENK = (217, 217, 223)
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
        masaustu = pygame.display.get_desktop_sizes()[0]
        if not all(masaustu):
            masaustu = (1920, 1080)
        en = min(YATAY[0], int(masaustu[0] * 0.88), int(masaustu[1] * 0.88 * YATAY[0] / YATAY[1]))
        self.pencere = pygame.display.set_mode((en, round(en * YATAY[1] / YATAY[0])), pygame.RESIZABLE)
        pygame.display.set_caption("Pong: yapay zekâ")
        self.yazi = {b: pygame.font.Font(None, b) for b in (22, 25, 28, 30, 34, 110)}
        self.tasarim = None
        self._yerlesim()
        self._olcek = (1.0, (0, 0))

    def _yerlesim(self):
        """Pencere genişse saha solda, beyin sağda (1280x720); dikse beyin altta (720x1280)."""
        pw, ph = self.pencere.get_size()
        tasarim = YATAY if pw > ph * 1.1 else DIKEY
        if tasarim == self.tasarim:
            return
        self.tasarim = tasarim
        self.ekran = pygame.Surface(tasarim)
        if tasarim == YATAY:
            self.ust = (20, 80, 640, 34)  # bilgi satırı: sol kenar, orta yükseklik, genişlik, yazı boyu
            self.saha = pygame.Rect(20, 114, 640, 480)
            self.durum = (340, 621)
            self.ag = pygame.Rect(690, 30, 570, 500)
            self.skala = pygame.Rect(745, 548, 460, 12)
            self.dugmeler = {ad: pygame.Rect(694 + i * 190, 622, 176, 70) for i, ad in enumerate(("yz", "ben", "hiz"))}
            self.dugme_yazi = 25
        else:
            self.ust = (0, 44, 720, 34)
            self.saha = pygame.Rect(20, 80, 680, 510)
            self.durum = (360, 615)
            self.ag = pygame.Rect(10, 650, 700, 400)
            self.skala = pygame.Rect(90, 1070, 540, 14)
            self.dugmeler = {ad: pygame.Rect(20 + i * 233, 1164, 214, 80) for i, ad in enumerate(("yz", "ben", "hiz"))}
            self.dugme_yazi = 30

    def tasarim_noktasi(self, nokta):
        """Penceredeki bir noktanın tasarımdaki yeri."""
        k, (ox, oy) = self._olcek
        return ((nokta[0] - ox) / k, (nokta[1] - oy) / k)

    def saha_y(self, nokta):
        """Penceredeki bir noktanın sahadaki yüksekliği (raketi fareyle sürüklemek için)."""
        y = self.tasarim_noktasi(nokta)[1]
        return min(max((y - self.saha.y) / self.saha.height * BOY, 0), BOY)

    def tiklanan_dugme(self, nokta):
        p = self.tasarim_noktasi(nokta)
        return next((ad for ad, kutu in self.dugmeler.items() if kutu.collidepoint(p)), None)

    def ciz(self, oyun, ust, durum, dugme_yazilari, agirliklar=None, degerler=None, secim=-1, top_gorunur=True):
        """Bir kareyi çizer. ust: 3 bilgi yazısı; agirliklar/degerler/secim: beyin çizimi için (yoksa çizilmez)."""
        self._yerlesim()
        e = self.ekran
        e.fill(ARKA)
        x0, y, en, boy = self.ust
        for i, metin in enumerate(ust):
            self._yaz(metin, boy, YAZI, (x0 + (i + 0.5) * en / 3, y), "orta")
        self._sahayi_ciz(oyun, top_gorunur)
        self._yaz(durum, 22, SOLUK, self.durum, "orta")
        if degerler is not None:
            self._beyni_ciz(agirliklar, degerler, secim)
        self._skalayi_ciz()
        fare = self.tasarim_noktasi(pygame.mouse.get_pos())
        for ad, kutu in self.dugmeler.items():
            pygame.draw.rect(e, DUGME_UST if kutu.collidepoint(fare) else DUGME, kutu, border_radius=14)
            self._yaz(dugme_yazilari[ad], self.dugme_yazi, YAZI, kutu.center, "orta")
        pw, ph = self.pencere.get_size()
        k = min(pw / self.tasarim[0], ph / self.tasarim[1])
        boyut = (round(self.tasarim[0] * k), round(self.tasarim[1] * k))
        self._olcek = (k, ((pw - boyut[0]) // 2, (ph - boyut[1]) // 2))
        self.pencere.fill(ARKA)
        self.pencere.blit(pygame.transform.smoothscale(e, boyut), self._olcek[1])
        pygame.display.flip()

    def _sahayi_ciz(self, oyun, top_gorunur):
        e, s, k = self.ekran, self.saha, self.saha.width / EN
        pygame.draw.rect(e, SAHA, s)
        for y in range(0, int(BOY), 20):  # orta çizgi
            pygame.draw.rect(e, CIZGI, (s.x + (EN / 2 - 1.5) * k, s.y + (y + 5) * k, 3 * k, 10 * k))
        pygame.draw.rect(e, CIZGI, s, 2)
        for i in range(2):  # büyük skorlar
            self._yaz(str(oyun.skor[i]), 110, (62, 62, 68), (s.x + EN * (0.25 + 0.5 * i) * k, s.y + 60), "orta")
        pygame.draw.rect(e, RAKIP_RENK, (s.x + (SOL_X - 8) * k, s.y + (oyun.sol - RAKET / 2) * k, 8 * k, RAKET * k))
        pygame.draw.rect(e, YZ_RENK, (s.x + SAG_X * k, s.y + (oyun.sag - RAKET / 2) * k, 8 * k, RAKET * k))
        if top_gorunur and 0 < oyun.x < EN:
            pygame.draw.rect(e, TOP_RENK, (s.x + (oyun.x - TOP / 2) * k, s.y + (oyun.y - TOP / 2) * k, TOP * k, TOP * k))

    def _beyni_ciz(self, agirliklar, degerler, secim):
        e, n, a = self.ekran, len(degerler), self.ag
        renk_degeri = []  # her düğüm için 0..1
        for k, v in enumerate(degerler):
            if k == n - 1:  # çıktı puanları -> olasılık (softmax)
                ust = np.exp(v - v.max())
                renk_degeri.append(ust / ust.sum())
            elif k == 0:  # girdiler zaten 0 ile 1 arasında
                renk_degeri.append(np.clip(v, 0, 1))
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
            pygame.draw.aaline(e, tuple(int(ARKA[i] + (255 - ARKA[i]) * parlaklik) for i in range(3)), p1, p2)

        for k in range(n):
            for i, p in enumerate(yerler[k]):
                pygame.draw.circle(e, (0, 0, 0), p, yaricap[k] + 2)
                pygame.draw.circle(e, renk(renk_degeri[k][i]), p, yaricap[k])
        if secim >= 0:
            pygame.draw.circle(e, (255, 255, 255), yerler[-1][secim], yaricap[-1] + 6, 3)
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
