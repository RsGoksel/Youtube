# Pong: Python

Pong ve onu oynamayı kendi kendine öğrenen küçük bir sinir ağı. Colab'a ve Godot'ya gerek yok; her şey Python,
kendi bilgisayarında çalışır. Solda oyun, sağında yapay zekânın beyni canlı çizilir; pencereyi dikleştirirsen beyin
altına geçer.

<img src="gorseller/ekran.jpg" width="480" alt="Solda Pong, sağında yapay zekânın canlı beyni">

## Kurulum

Python 3.10 ya da daha yenisi gerekir. Ekran kartı gerekmez.

```
git clone https://github.com/RsGoksel/Youtube
cd Youtube/Games/Pong/Python
pip install -r requirements.txt
```

PyTorch büyük bir indirmedir. Linux'ta ekran kartın yoksa önce daha küçük olan işlemci sürümünü kur:
`pip install torch --index-url https://download.pytorch.org/whl/cpu`

## Oyna ya da izle

```
python oyna.py
```

Hazır yapay zekâ sağdaki mavi raketi oynar, soldakini basit bir bot. Düğmelere fareyle basabilir ya da tuşları
kullanabilirsin:

| Tuş | Ne yapar? |
|---|---|
| **Y** | Yapay zekâ oynasın (bota karşı) |
| **B** | Ben oynayayım: soldaki raket senin; oklar ya da W / S, fareyle sürükleyerek de olur |
| **H** | Hız: 1x, 3x, 10x |
| **Esc** | Çıkış |

Sen oynarken de beyin çalışır: beyaz halka, yapay zekânın o an seçtiği hamle.

## Kendi yapay zekânı eğit

```
python egit.py
python oyna.py --beyin benim_beyin.pt
```

`egit.py` 64 maçı aynı anda ekransız oynatır ve kazanma oranını yazar. Varsayılan 1 milyon adım; Mac'te (M3 Pro)
yaklaşık 10 saniye sürer, kazanma oranı %60 civarına çıkar. Daha uzun eğitim daha iyi oynar:
`python egit.py --adim 3000000` (%70 civarı).

## Ekranda ne var?

- **Sahanın üstünde:** skorlar ve yapay zekânın bu oturumdaki kazanma oranı.
- **Saha:** solda rakip (bot ya da sen), sağda mavi raketiyle yapay zekâ.
- **Beyin, soldan sağa:** yapay zekânın gördüğü 7 sayı, gizli katmanlar (16 ve 8 nöron), karar (yukarı, dur, aşağı).
  Düğümün rengi o anki değeri (mavi düşük, kırmızı yüksek), çizginin parlaklığı o bağlantıdan geçen sinyali gösterir.
  Beyaz halka seçilen hamle.

## Yapay zekâ nasıl öğreniyor?

- **Gördüğü 7 sayı** (hepsi 0 ile 1 arasında): topun yeri ve hızı, kendi raketinin ve rakibin yeri, topla kendi
  raketi arasındaki dikey fark.
- **Yapabildiği 3 şey:** yukarı, dur, aşağı.
- **Ödül:** sayı kazanırsa +1, kaçırırsa −1, topa her vuruşta biraz artı; top gelirken raketini topun hizasına
  yaklaştırırsa çok az artı, uzaklaştırırsa çok az eksi.
- **Beyin:** 7 → 16 → 8 → 3 nöronluk bir sinir ağı (PyTorch).
- **Öğrenme (PPO):** 64 maç 128 adım oynanır; her hamle için "beklenenden iyi mi gitti?" hesaplanır ve ağ iyi giden
  hamleleri biraz daha olası yapacak şekilde güncellenir. Bu binlerce kez tekrar eder.
- **Rakip:** basit bir bot. Topu izler ama yapay zekâdan yavaştır; yapay zekâ sayıyı, topu raketin kenarıyla vurup
  dik açıyla göndererek almayı öğrenir.

## Dosyalar

| Dosya | İçinde ne var? |
|---|---|
| `pong.py` | Oyunun kuralları (`Pong`) ve 64 maçı aynı anda oynatan eğitim ortamı (`Ortam`) |
| `beyin.py` | Yapay zekâ: ödül (`odul`), sinir ağı (`Beyin`), öğrenme (`egit`), kaydetme ve yükleme |
| `ekran.py` | pygame ile çizim: saha, canlı beyin, renk skalası, düğmeler |
| `oyna.py` | Pencere ve kontroller |
| `egit.py` | Eğitim; sonucu `.pt` dosyasına kaydeder |
| `hazir_beyin.pt` | Hazır yapay zekâ (3 milyon adım, kazanma %72) |

## Kurcalamak istersen

- **Ödül:** `beyin.py`'deki `odul()` içinden yaklaşma ödülünü (`0.01 * yaklasti`) sil. Öğrenme ne kadar yavaşlıyor?
- **Beyin:** `beyin.py`'de `Beyin`'in `gizli=(16, 8)` varsayılanını `(32, 16)` ya da `(8,)` yap; ekran yeni boya uyar.
- **Rakip:** `pong.py`'de `HIZ_BOT`'u artır; bot hızlanınca yapay zekâ nasıl oynamayı öğreniyor?
- **Top:** `pong.py`'de `HIZ_ILK` ve `HIZ_MAX`.

Aynı oyun ve aynı yapay zekâ kurulumsuz, tarayıcıda: [../Google-Colab](../Google-Colab)
