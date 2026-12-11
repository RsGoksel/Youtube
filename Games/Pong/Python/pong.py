"""Pong oyununun kuralları ve aynı anda birçok oyunu oynatan eğitim ortamı. Burada çizim yok.

Yapay zekâ sağdaki raketi oynar. Soldaki raketi eğitimde basit bir bot oynar; ekranda bot ya da sen.
Ekran (oyna.py) ve eğitim (egit.py) aynı kuralları kullanır.
"""
import math
import random

import numpy as np

EN, BOY = 400, 300  # saha
RAKET = 60  # raketin boyu
SOL_X, SAG_X = 24, 376  # raketlerin topa bakan yüzü
TOP = 8  # topun kenarı
HIZ_ILK, HIZ_MAX = 6.0, 11.0  # topun ilk ve en yüksek hızı (adım başına)
HIZ_RAKET, HIZ_BOT = 7.0, 4.5  # raketlerin adım başına en yüksek hızı
GOZLEM_ADLARI = ["top x", "top y", "top hız x", "top hız y", "raketim", "rakip", "top - raket"]
HAMLE_ADLARI = ["yukarı", "dur", "aşağı"]


class Pong:
    """Tek bir maç. Her sayı ayrı bir bölümdür: top ortadan yeniden atılır."""

    def __init__(self, tohum=None):
        self.rng = random.Random(tohum)
        self.skor = [0, 0]  # [rakip, yapay zekâ]
        self.sol = self.sag = BOY / 2  # raketlerin orta noktası
        self.vurdu = self.kacirdi = self.kazandi = False
        self.yaklasti = 0
        self.yeni_top()

    def yeni_top(self):
        aci = self.rng.uniform(-0.5, 0.5)
        yon = self.rng.choice((-1, 1))
        self.x, self.y = EN / 2, BOY / 2 + self.rng.uniform(-80, 80)
        self.vx, self.vy = yon * HIZ_ILK * math.cos(aci), HIZ_ILK * math.sin(aci)
        self.vurus = 0  # bu sayıda yapay zekânın vuruşu

    def adim(self, hamle, sol_hamle=None):
        """Bir adım. hamle: sağ raket (0 yukarı, 1 dur, 2 aşağı). sol_hamle verilmezse sol raketi bot oynar.
        Olaylar: vurdu (yapay zekâ topa vurdu), kacirdi (sayı kaybetti), kazandi (sayı kazandı),
        yaklasti (top gelirken raket topun hizasına yaklaştı: 1, uzaklaştı: -1, yoksa 0)."""
        self.vurdu = self.kacirdi = self.kazandi = False
        once_fark = abs(self.y - self.sag)
        self.sag = self._kaydir(self.sag, (-HIZ_RAKET, 0, HIZ_RAKET)[hamle])
        fark = abs(self.y - self.sag)
        self.yaklasti = 0 if self.vx < 0 or fark == once_fark else (1 if fark < once_fark else -1)
        if sol_hamle is None:
            self.sol = self._kaydir(self.sol, self._bot())
        else:
            self.sol = self._kaydir(self.sol, (-HIZ_RAKET, 0, HIZ_RAKET)[sol_hamle])
        r = TOP / 2
        once = self.x
        self.x += self.vx
        self.y += self.vy
        if self.y < r or self.y > BOY - r:  # üst ve alt duvar
            self.y = 2 * r - self.y if self.y < r else 2 * (BOY - r) - self.y
            self.vy = -self.vy
        if self.vx > 0 and once + r < SAG_X <= self.x + r and abs(self.y - self.sag) <= RAKET / 2 + r:
            self.x = SAG_X - r
            self._sektir(self.sag, -1)
            self.vurdu, self.vurus = True, self.vurus + 1
        elif self.vx < 0 and once - r > SOL_X >= self.x - r and abs(self.y - self.sol) <= RAKET / 2 + r:
            self.x = SOL_X + r
            self._sektir(self.sol, 1)
        elif self.x > EN + r:
            self.kacirdi = True
            self.skor[0] += 1
        elif self.x < -r:
            self.kazandi = True
            self.skor[1] += 1

    def gozlem(self):
        """Yapay zekânın gördüğü 7 sayı (GOZLEM_ADLARI sırasıyla), hepsi 0 ile 1 arasında."""
        return [self.x / EN, self.y / BOY, self.vx / HIZ_MAX / 2 + 0.5, self.vy / HIZ_MAX / 2 + 0.5,
                self.sag / BOY, self.sol / BOY, (self.y - self.sag) / BOY / 2 + 0.5]

    def _kaydir(self, y, hiz):
        return min(max(y + hiz, RAKET / 2), BOY - RAKET / 2)

    def _bot(self):
        """Basit rakip: top kendine gelirken topu, giderken ortayı izler; yapay zekâdan yavaştır."""
        hedef = self.y if self.vx < 0 else BOY / 2
        fark = hedef - self.sol
        return 0 if abs(fark) < 4 else max(-HIZ_BOT, min(HIZ_BOT, fark))

    def _sektir(self, raket, yon):
        """Top raketin neresine çarptıysa o açıyla döner: ortası düz, kenarları dik."""
        yer = max(-1.0, min(1.0, (self.y - raket) / (RAKET / 2 + TOP / 2)))
        hiz = min(HIZ_MAX, math.hypot(self.vx, self.vy) * 1.05)
        aci = yer * 0.9
        self.vx, self.vy = yon * hiz * math.cos(aci), hiz * math.sin(aci)


class Ortam:
    """Eğitim için aynı anda `oyun_sayisi` maç. Her sayı bir bölümdür; biten sayıdan sonra top yeniden atılır.

    sifirla()       -> gözlemler (oyun_sayisi x 7)
    adim(hamleler)  -> gözlemler, olaylar {"vurdu", "kacirdi", "kazandi", "yaklasti"}, bitti (sayı bitti mi),
                       biten sayıların sonucu (1 kazandı, 0 kaybetti)
    """

    def __init__(self, oyun_sayisi=64, tohum=1):
        self.oyunlar = [Pong(tohum * 100003 + i) for i in range(oyun_sayisi)]
        self.oyun_sayisi = oyun_sayisi
        self.gozlem_sayisi, self.hamle_sayisi = len(GOZLEM_ADLARI), len(HAMLE_ADLARI)

    def sifirla(self):
        for oyun in self.oyunlar:
            oyun.yeni_top()
        return self._gozlemler()

    def adim(self, hamleler):
        n = self.oyun_sayisi
        olay = {ad: np.zeros(n, np.float32) for ad in ("vurdu", "kacirdi", "kazandi", "yaklasti")}
        bitti, sonuc = np.zeros(n, np.float32), []
        for i, (oyun, hamle) in enumerate(zip(self.oyunlar, hamleler)):
            oyun.adim(int(hamle))
            for ad in olay:
                olay[ad][i] = getattr(oyun, ad)
            if oyun.kacirdi or oyun.kazandi:
                bitti[i] = 1
                sonuc.append(int(oyun.kazandi))
                oyun.yeni_top()
        return self._gozlemler(), olay, bitti, sonuc

    def _gozlemler(self):
        return np.array([oyun.gozlem() for oyun in self.oyunlar], dtype=np.float32)
