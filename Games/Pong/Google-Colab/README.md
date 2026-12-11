# Pong: Google Colab

Pong ve onu oynamayı kendi kendine öğrenen küçük bir sinir ağı, Colab'ın içinde. Kurulum yok: linke tıkla, oyun not
defterinin içinde açılır. GPU gerekmez. Solda oyun, sağında yapay zekânın beyni canlı çizilir; pencere dikse beyin altta.

<img src="gorseller/ekran.jpg" width="480" alt="Solda Pong, sağında yapay zekânın canlı beyni">

| Sürüm | İçerik | Colab |
|---|---|---|
| [Basic](Basic) | Kod yok: oyunu aç, yapay zekâya karşı oyna, kendi yapay zekânı eğit. | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Pong/Google-Colab/Basic/Pong-Basic.ipynb) |
| [Advanced](Advanced) | Yapay zekâ tarafı açık (Python, PyTorch): ödül, sinir ağı, PPO ile öğrenme. | [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RsGoksel/Youtube/blob/main/Games/Pong/Google-Colab/Advanced/Pong-Advanced.ipynb) |

## Nasıl çalışıyor?

- `godot/`: oyunun Godot 4.8 projesi. Oyun senin tarayıcında çalışır; eğitimde ekransız açılır ve 64 maç halinde
  Python'a bağlanır.
  - `pong_game.gd`: kurallar, yapay zekânın gördüğü 7 sayı ve her adımın olayları (vurdu, kaçırdı, kazandı, yaklaştı).
  - `main.gd` ekran ve kontroller, `net_view.gd` canlı beyin çizimi, `brain.gd` eğitilen ağı oyunun içinde çalıştırır.
  - `trainer.gd` eğitimde oyunu Python'a bağlar, `brain.json` hazır yapay zekâ.
- `yz/`: not defterlerinin kullandığı yardımcılar.
  - `godot.py`: Godot'yu kurar, oyunun web sürümünü üretir ve Colab hücresinde açar (`kur`, `oyunu_goster`).
  - `ortam.py`: oyun ile Python arasındaki köprü (`GodotOrtami`) ve eğitilen ağı oyuna yazma (`beyni_kaydet`).
    Olayların adlarını oyun kendisi bildirir, bu yüzden köprü başka oyunlarda da aynen kullanılabilir.
  - `ogren.py`: yapay zekâ: ödül, sinir ağı ve PPO. Advanced not defteri bu dosyanın bölümlerini gösterir.
  - `sunucu.py`: oyunun web sürümünü Colab'da sunar.
- `araclar/notebook_yap.py`: not defterlerini üretir.
- `egit.py`: hazır yapay zekâyı bilgisayarında yeniden eğitmek için
  (`YZ_GODOT=<Godot programının yolu> python egit.py --adim 3000000 --hazir`).

Colab olmadan, yalnızca Python ile çalışan sürüm: [../Python](../Python)
