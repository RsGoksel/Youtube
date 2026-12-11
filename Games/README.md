# Games

Godot'da yazılmış küçük oyunlar ve onları oynamayı kendi kendine öğrenen sinir ağları. Her oyun bir Colab not
defterinde açılır: oyunu oynarsın, kendi yapay zekânı eğitir ve onu oynatırsın. GPU gerekmez.

| Oyun | Colab |
|---|---|
| Snake-Game (yılan) | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Snake-Game/Snake-Game.ipynb) |

## Nasıl çalışıyor?

- `Snake-Game/`: Godot 4.8 projesi.
  - `snake_game.gd`: oyunun kuralları, ödül ve yapay zekânın gördükleri. Not defterinde görünen tek oyun dosyası.
  - `main.gd`: ekran ve kontroller. `brain.gd`: sinir ağını oyunun içinde çalıştırır (web'de de).
    `trainer.gd`: eğitimde oyunu ekransız açıp Python'a bağlar.
  - `brain.json`: hazır yapay zekâ.
- `yz/`: Colab yardımcıları.
  - `kur()`: Godot'yu ve Stable-Baselines3'ü kurar.
  - `oyunu_goster(oyun, genislik, yukseklik)`: oyunun web sürümünü üretir ve hücrenin içinde açar.
  - `godot_ortami(oyun)`: oyunu 64 kopya halinde, Stable-Baselines3'ün anladığı bir ortam olarak açar.
  - `beyni_kaydet(model, oyun)`: eğitilen ağı oyunun okuduğu `brain.json`'a yazar.
- `egit.py`: bilgisayarında eğitmek için.
- `araclar/notebook_yap.py`: not defterini `snake_game.gd`'den üretir.

## Bilgisayarında eğitmek

```
pip install stable-baselines3
YZ_GODOT=<Godot programının yolu> python egit.py --adim 2000000 --cikti Snake-Game/brain.json
```

Mac (M3 Pro) 2 milyon adımı yaklaşık 26 saniyede eğitir (ortalama skor 25); Colab 1 milyon adımı yaklaşık 36 saniyede.
