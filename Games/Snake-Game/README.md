# Snake-Game

Bir yılan oyunu ve onu oynamayı kendi kendine öğrenen küçük bir sinir ağı. Oyun Colab'ın içinde açılır.

![Oyun ekranı: solda tahta, sağda yapay zekânın beyni](gorseller/ekran.jpg)

| Sürüm | İçerik | Colab |
|---|---|---|
| [Basic](Basic) | Kod yok: oyunu aç, oyna, kendi yapay zekânı eğit. | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Snake-Game/Basic/Snake-Game-Basic.ipynb) |
| [Advanced](Advanced) | Yapay zekâ tarafı açık (Python, PyTorch): ödül, sinir ağı, PPO ile öğrenme. | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Snake-Game/Advanced/Snake-Game-Advanced.ipynb) |

`godot/` oyunun Godot 4.8 projesi: `snake_game.gd` kurallar ve yapay zekânın gördükleri, `main.gd` ekran ve
kontroller, `brain.gd` eğitilen ağı oyunun içinde çalıştırır, `trainer.gd` eğitimde oyunu Python'a bağlar,
`brain.json` hazır yapay zekâ.
