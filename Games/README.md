# Games

Godot'da yazılmış küçük oyunlar ve onları oynamayı kendi kendine öğrenen sinir ağları. Her oyunun iki Colab not
defteri var: **Basic** (kod yok, oyna ve eğit) ve **Advanced** (yapay zekâ kodu açık). GPU gerekmez.

| Oyun | Basic | Advanced |
|---|---|---|
| [Snake-Game](Snake-Game) (yılan) | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Snake-Game/Basic/Snake-Game-Basic.ipynb) | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Snake-Game/Advanced/Snake-Game-Advanced.ipynb) |

## Nasıl çalışıyor?

- `<Oyun>/godot/`: Godot projesi. Oyun ekranda senin tarayıcında çalışır; eğitimde ekransız açılır ve 64 kopya
  halinde Python'a bağlanır.
- `yz/`: not defterlerinin kullandığı yardımcılar.
  - `godot.py`: Godot'yu kurar, oyunun web sürümünü üretir ve Colab hücresinde açar (`kur`, `oyunu_goster`).
  - `ortam.py`: oyun ile Python arasındaki köprü (`GodotOrtami`) ve eğitilen ağı oyuna yazma (`beyni_kaydet`).
  - `ogren.py`: yapay zekâ: ödül, sinir ağı ve PPO. Advanced not defteri bu dosyanın bölümlerini gösterir.
  - `sunucu.py`: oyunun web sürümünü Colab'da sunar.
- `araclar/notebook_yap.py`: not defterlerini üretir.
- `egit.py`: bilgisayarında eğitmek için.

## Bilgisayarında eğitmek

```
pip install torch numpy
YZ_GODOT=<Godot programının yolu> python egit.py --adim 3000000 --hazir
```

`--hazir` sonucu oyunun hazır yapay zekâsı yapar. Mac'te (M3 Pro) 3 milyon adım yaklaşık 36 saniye sürer, ortalama skor 24.
