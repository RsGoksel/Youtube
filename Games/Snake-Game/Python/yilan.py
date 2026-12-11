"""Yılan oyununun kuralları ve aynı anda birçok oyunu oynatan eğitim ortamı. Burada çizim yok.

Ekran (oyna.py) ve eğitim (egit.py) aynı kuralları kullanır; yapay zekâ tam olarak ekrandaki oyunla eğitilir.
"""
import random

import numpy as np

G, Y = 15, 15  # tahtanın genişliği ve yüksekliği
YONLER = [(0, -1), (1, 0), (0, 1), (-1, 0)]  # yukarı, sağ, aşağı, sol (saat yönünde)
GOZLEM_ADLARI = ["önde engel", "sağda engel", "solda engel", "yön yukarı", "yön sağ", "yön aşağı", "yön sol",
                 "yem yukarıda", "yem sağda", "yem aşağıda", "yem solda"]
HAMLE_ADLARI = ["düz", "sağa", "sola"]


class Yilan:
    """Tek bir oyun."""

    def __init__(self, tohum=None, aclik_siniri=G * Y):
        self.rng = random.Random(tohum)
        self.aclik_siniri = aclik_siniri  # bu kadar adım yem yemezse oyun biter (0 = sınırsız)
        self.sifirla()

    def sifirla(self):
        x, y = G // 2, Y // 2
        self.govde = [(x, y), (x - 1, y), (x - 2, y)]  # govde[0] baş
        self.dolu = set(self.govde)  # gövdenin kapladığı kareler (hızlı arama için)
        self.yon = 1  # YONLER içindeki sırası: sağ
        self.canli, self.skor, self.ac_adim = True, 0, 0
        self.yedi, self.yaklasti = False, 0  # son adımın olayları
        self._yem_koy()

    def engel(self, nokta):
        """Duvar ya da gövde mi? Kuyruğun ucu bir sonraki adımda çekileceği için engel sayılmaz."""
        x, y = nokta
        return not (0 <= x < G and 0 <= y < Y) or (nokta in self.dolu and nokta != self.govde[-1])

    def don(self, hamle):
        """Göreli hamleyi (0 düz, 1 sağa, 2 sola) yeni yöne çevirir."""
        return (self.yon + (0, 1, 3)[hamle]) % 4

    def adim(self, yon):
        """Bir adım ilerler. Ödülü yapay zekâ bu adımın olaylarından hesaplar: yedi, canli, yaklasti."""
        self.yedi, self.yaklasti = False, 0
        if not self.canli:
            return
        if yon != (self.yon + 2) % 4:  # geri dönemez
            self.yon = yon
        dx, dy = YONLER[self.yon]
        bas = (self.govde[0][0] + dx, self.govde[0][1] + dy)
        self.ac_adim += 1
        if self.engel(bas) or (self.aclik_siniri and self.ac_adim > self.aclik_siniri):
            self.canli = False
            return
        once = self._uzaklik(self.govde[0])
        if bas == self.yem:
            self.govde.insert(0, bas)
            self.dolu.add(bas)
            self.yedi, self.skor, self.ac_adim = True, self.skor + 1, 0
            self._yem_koy()
            return
        self.dolu.discard(self.govde.pop())  # kuyruk çekilir
        self.govde.insert(0, bas)
        self.dolu.add(bas)
        self.yaklasti = 1 if self._uzaklik(bas) < once else -1

    def gozlem(self):
        """Yapay zekânın gördüğü 11 sayı (GOZLEM_ADLARI sırasıyla); hepsi 0 ya da 1."""
        x, y = self.govde[0]
        engeller = []
        for hamle in range(3):  # önünde, sağında, solunda
            dx, dy = YONLER[self.don(hamle)]
            engeller.append(self.engel((x + dx, y + dy)))
        yx, yy = self.yem
        yonler = [self.yon == i for i in range(4)]
        yem = [yy < y, yx > x, yy > y, yx < x]
        return [float(v) for v in engeller + yonler + yem]

    def _uzaklik(self, nokta):
        return abs(nokta[0] - self.yem[0]) + abs(nokta[1] - self.yem[1])

    def _yem_koy(self):
        bos = [(x, y) for y in range(Y) for x in range(G) if (x, y) not in self.dolu]
        if not bos:  # tahta doldu
            self.canli = False
            return
        self.yem = self.rng.choice(bos)


class Ortam:
    """Eğitim için aynı anda `oyun_sayisi` oyun. Biten oyun hemen baştan başlar.

    sifirla()       -> gözlemler (oyun_sayisi x 11)
    adim(hamleler)  -> gözlemler, olaylar {"yedi", "oldu", "yaklasti"}, bu adımda biten oyunların skorları
    """

    def __init__(self, oyun_sayisi=64, tohum=1):
        self.oyunlar = [Yilan(tohum * 100003 + i) for i in range(oyun_sayisi)]
        self.oyun_sayisi = oyun_sayisi
        self.gozlem_sayisi, self.hamle_sayisi = len(GOZLEM_ADLARI), len(HAMLE_ADLARI)

    def sifirla(self):
        for oyun in self.oyunlar:
            oyun.sifirla()
        return self._gozlemler()

    def adim(self, hamleler):
        n = self.oyun_sayisi
        olay = {"yedi": np.zeros(n, np.float32), "oldu": np.zeros(n, np.float32), "yaklasti": np.zeros(n, np.float32)}
        biten = []
        for i, (oyun, hamle) in enumerate(zip(self.oyunlar, hamleler)):
            oyun.adim(oyun.don(int(hamle)))
            olay["yedi"][i], olay["yaklasti"][i] = oyun.yedi, oyun.yaklasti
            if not oyun.canli:
                olay["oldu"][i] = 1
                biten.append(oyun.skor)
                oyun.sifirla()
        return self._gozlemler(), olay, biten

    def _gozlemler(self):
        return np.array([oyun.gozlem() for oyun in self.oyunlar], dtype=np.float32)
