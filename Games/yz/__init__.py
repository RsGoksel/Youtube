"""Colab'da Godot oyunlarını oynatmak ve onları oynayan yapay zekâyı eğitmek için yardımcılar.

    import yz
    yz.kur()                                       # Godot'yu ve eğitim kütüphanesini kurar
    yz.oyunu_goster("Snake-Game", 450, 800)        # oyunu hücrenin içinde açar
    ortam = yz.godot_ortami("Snake-Game")          # eğitim için: oyun ekransız, 64 yılan aynı anda
    yz.beyni_kaydet(model, "Snake-Game")           # eğitilen ağı oyuna yazar
"""
from .godot import derle, kur, oyunu_goster


def __getattr__(name):
    # Eğitim kısmı stable-baselines3 ister; kur() onu kurduktan sonra yüklensin diye geç içe aktarılır.
    if name in ("godot_ortami", "beyni_kaydet", "Ilerleme"):
        from . import ortam
        return getattr(ortam, name)
    raise AttributeError(name)
