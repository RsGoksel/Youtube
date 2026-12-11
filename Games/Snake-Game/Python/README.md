# Snake-Game: Python

Yılan oyunu ve onu oynamayı kendi kendine öğrenen küçük bir sinir ağı. Colab'a ve Godot'ya gerek yok; her şey
Python, kendi bilgisayarında çalışır. Solda oyun, sağda yapay zekânın beyni canlı çizilir.

<img src="gorseller/ekran.jpg" width="480" alt="Solda yılan oyunu, sağda yapay zekânın canlı beyni">

## Kurulum

Python 3.10 ya da daha yenisi gerekir. Ekran kartı gerekmez.

```
git clone https://github.com/RsGoksel/Youtube
cd Youtube/Games/Snake-Game/Python
pip install -r requirements.txt
```

PyTorch büyük bir indirmedir. Linux'ta ekran kartın yoksa önce daha küçük olan işlemci sürümünü kur:
`pip install torch --index-url https://download.pytorch.org/whl/cpu`

## Oyna ya da izle

```
python oyna.py
```

Hazır yapay zekâ oynamaya başlar. Düğmelere fareyle basabilir ya da tuşları kullanabilirsin:

| Tuş | Ne yapar? |
|---|---|
| **Y** | Yapay zekâ oynasın |
| **B** | Ben oynayayım: oklar ya da WASD ile oyna |
| **H** | Hız: 1x, 3x, 10x |
| **Esc** | Çıkış |

Sen oynarken de beyin çalışır: beyaz halka, yapay zekânın senin yerinde ne yapacağını gösterir.

## Kendi yapay zekânı eğit

```
python egit.py
python oyna.py --beyin benim_beyin.pt
```

`egit.py` 64 yılanı aynı anda ekransız oynatır ve ilerlemeyi yazar. Varsayılan 1 milyon adım; Mac'te (M3 Pro)
yaklaşık 10 saniye sürer, ortalama skor 20 civarına çıkar. Daha uzun eğitim daha iyi oynar:
`python egit.py --adim 3000000`.

## Ekranda ne var?

- **Üstte:** kaçıncı oyun, skor (yenen yem) ve kalan hamle: yem yemezse kaç adım sonra açlıktan ölür.
- **Tahta:** yeşil yılan (açık yeşil olan baş), kırmızı yem.
- **Beyin, soldan sağa:** yapay zekânın gördüğü 11 sayı, gizli katmanlar (16 ve 8 nöron), karar (düz, sağa, sola).
  Düğümün rengi o anki değeri (mavi düşük, kırmızı yüksek), çizginin parlaklığı o bağlantıdan geçen sinyali gösterir.
  Beyaz halka seçilen hamle.

## Yapay zekâ nasıl öğreniyor?

- **Gördüğü 11 sayı** (hepsi 0 ya da 1): önünde, sağında, solunda engel var mı; hangi yöne gidiyor; yem yukarıda mı,
  sağda mı, aşağıda mı, solda mı.
- **Yapabildiği 3 şey:** düz git, sağa dön, sola dön. Yılan geri dönemez, bu yüzden 4 değil 3.
- **Ödül:** yem yerse +1, ölürse −1; yeme yaklaşırsa biraz artı, uzaklaşırsa biraz eksi.
- **Beyin:** 11 → 16 → 8 → 3 nöronluk bir sinir ağı (PyTorch).
- **Öğrenme (PPO):** 64 yılan 128 adım oynar; her hamle için "beklenenden iyi mi gitti?" hesaplanır ve ağ iyi giden
  hamleleri biraz daha olası yapacak şekilde güncellenir. Bu binlerce kez tekrar eder.

## Dosyalar

| Dosya | İçinde ne var? |
|---|---|
| `yilan.py` | Oyunun kuralları (`Yilan`) ve 64 oyunu aynı anda oynatan eğitim ortamı (`Ortam`) |
| `beyin.py` | Yapay zekâ: ödül (`odul`), sinir ağı (`Beyin`), öğrenme (`egit`), kaydetme ve yükleme |
| `ekran.py` | pygame ile çizim: tahta, canlı beyin, renk skalası, düğmeler |
| `oyna.py` | Pencere ve kontroller |
| `egit.py` | Eğitim; sonucu `.pt` dosyasına kaydeder |
| `hazir_beyin.pt` | Hazır yapay zekâ (3 milyon adım, ortalama skor 22.6) |

## Kurcalamak istersen

- **Ödül:** `beyin.py`'deki `odul()` içinden yaklaşma ödülünü (`0.01 * yaklasti`) sil. Öğrenme ne kadar yavaşlıyor?
- **Beyin:** `beyin.py`'de `Beyin`'in `gizli=(16, 8)` varsayılanını `(32, 16)` ya da `(8,)` yap; ekran yeni boya uyar.
- **Daha fazlasını göster:** `yilan.py`'de `gozlem()` ve `GOZLEM_ADLARI`'na yeni bir sayı ekle (ör. kuyruğun yönü),
  sonra yeniden eğit.
- **Tahta:** `yilan.py`'de `G` ve `Y`'yi birlikte değiştir (ör. ikisi de 20); kare kalmalı.

Aynı oyun ve aynı yapay zekâ kurulumsuz, tarayıcıda: [../Google-Colab](../Google-Colab)
