# Snake-Game: Google Colab

Yılan oyunu ve onu oynamayı kendi kendine öğrenen küçük bir sinir ağı, Colab'ın içinde. Kurulum yok: linke tıkla,
oyun not defterinin içinde açılır. GPU gerekmez.

<img src="gorseller/ekran.jpg" width="480" alt="Oyun ekranı: solda tahta, sağda yapay zekânın beyni">

| Sürüm | İçerik | Colab |
|---|---|---|
| [Basic](Basic) | Kod yok: oyunu aç, oyna, kendi yapay zekânı eğit. | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Snake-Game/Google-Colab/Basic/Snake-Game-Basic.ipynb) |
| [Advanced](Advanced) | Yapay zekâ tarafı açık (Python, PyTorch): ödül, sinir ağı, PPO ile öğrenme. | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Snake-Game/Google-Colab/Advanced/Snake-Game-Advanced.ipynb) |

## Nasıl çalışıyor?

- `godot/`: oyunun Godot 4.8 projesi. Oyun senin tarayıcında çalışır; eğitimde ekransız açılır ve 64 kopya halinde
  Python'a bağlanır.
  - `snake_game.gd`: kurallar ve yapay zekânın gördüğü 11 sayı.
  - `main.gd` ekran ve kontroller, `net_view.gd` canlı beyin çizimi, `brain.gd` eğitilen ağı oyunun içinde çalıştırır.
  - `trainer.gd` eğitimde oyunu Python'a bağlar, `brain.json` hazır yapay zekâ.
- `yz/`: not defterlerinin kullandığı yardımcılar.
  - `godot.py`: Godot'yu kurar, oyunun web sürümünü üretir ve Colab hücresinde açar (`kur`, `oyunu_goster`).
  - `ortam.py`: oyun ile Python arasındaki köprü (`GodotOrtami`) ve eğitilen ağı oyuna yazma (`beyni_kaydet`).
  - `ogren.py`: yapay zekâ: ödül, sinir ağı ve PPO. Advanced not defteri bu dosyanın bölümlerini gösterir.
  - `sunucu.py`: oyunun web sürümünü Colab'da sunar.
- `araclar/notebook_yap.py`: not defterlerini üretir.
- `egit.py`: hazır yapay zekâyı bilgisayarında yeniden eğitmek için
  (`YZ_GODOT=<Godot programının yolu> python egit.py --adim 3000000 --hazir`).

Colab olmadan, yalnızca Python ile çalışan sürüm: [../Python](../Python)
