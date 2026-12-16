import io
import wave

import numpy as np
import pytest

from ignis_cerebro import wav_em_bytes
from ignis_cerebro.modelos import KOKORO, caminho, esta_baixado
from ignis_cerebro.voz import Fala, falar_por_frases


class SintetizadorFalso:
    def __init__(self) -> None:
        self.pedidos = []

    def falar(self, texto, idioma):
        self.pedidos.append((texto, idioma))
        return Fala(np.zeros(2400, np.float32), 24000, texto, 0.01)


def test_fala_uma_frase_de_cada_vez_no_idioma_pedido():
    sintetizador = SintetizadorFalso()
    texto = "Você tem duas contas esta semana. A de luz vence na quarta."
    falas = list(falar_por_frases(sintetizador, texto, "pt"))
    assert len(falas) == 2
    assert sintetizador.pedidos == [
        ("Você tem duas contas esta semana.", "pt"),
        ("A de luz vence na quarta.", "pt"),
    ]
    assert falas[0].duracao == 0.1


def test_wav_em_bytes_gera_um_wav_valido():
    audio = np.linspace(-1, 1, 24000, dtype=np.float32)
    with wave.open(io.BytesIO(wav_em_bytes(audio, 24000))) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (
            24000,
            1,
            2,
        )
        assert wav.getnframes() == 24000


@pytest.mark.skipif(not esta_baixado(KOKORO), reason="Kokoro não baixado")
def test_kokoro_real_fala_em_portugues_e_em_ingles():
    from ignis_cerebro.voz import SintetizadorKokoro

    sintetizador = SintetizadorKokoro(caminho(KOKORO))
    for idioma, texto in (("pt", "Pois não?"), ("en", "At your command.")):
        fala = sintetizador.falar(texto, idioma)
        assert fala.taxa == 24000
        assert fala.audio.dtype == np.float32
        assert 0.3 < fala.duracao < 5
        assert np.abs(fala.audio).max() > 0.05


@pytest.mark.skipif(not esta_baixado(KOKORO), reason="Kokoro não baixado")
def test_voz_inexistente_avisa():
    from ignis_cerebro.voz import SintetizadorKokoro

    with pytest.raises(ValueError, match="não existe"):
        SintetizadorKokoro(caminho(KOKORO), voz="xx_ninguem")
