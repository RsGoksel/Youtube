"""Colab'da Godot oyunlarını oynatmak ve onları oynayan yapay zekâyı eğitmek için yardımcılar.

    import yz
    yz.kur()                                       # Godot'yu kurar
    yz.oyunu_goster("Pong", 1000, 560)             # oyunu hücrenin içinde açar
    yz.egit("Pong", 1_000_000)                     # Basic: yapay zekâyı eğitir ve oyuna yazar

    ortam = yz.GodotOrtami("Pong")                 # Advanced: oyun ekransız, 64 maç aynı anda
    yz.beyni_kaydet(beyin.politika, "Pong", adim, sonuclar)
"""
from .godot import derle, kur, oyunu_goster


def __getattr__(name):
    # Eğitim kısmı PyTorch ister; yalnızca kullanılınca yüklensin.
    if name in ("GodotOrtami", "beyni_kaydet"):
        from . import ortam
        return getattr(ortam, name)
    if name == "egit":
        from .ogren import egit_ve_kaydet
        return egit_ve_kaydet
    raise AttributeError(name)
