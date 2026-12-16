"""Transforma o texto da resposta em voz com o Kokoro, na CPU."""

import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from ignis_cerebro.preparo import Idioma, dividir_em_frases, preparar

log = logging.getLogger(__name__)

SOTAQUE = {"pt": "pt-br", "en": "en-gb"}
"""Como o espeak-ng lê cada idioma. A voz bm_daniel é britânica (D66)."""


@dataclass(frozen=True)
class Fala:
    audio: np.ndarray
    """float32, mono, entre -1 e 1."""
    taxa: int
    texto: str
    """O texto já preparado, como foi falado."""
    segundos: float
    """Quanto tempo a síntese levou."""

    @property
    def duracao(self) -> float:
        return len(self.audio) / self.taxa


class Sintetizador(Protocol):
    def falar(self, texto: str, idioma: Idioma) -> Fala: ...


class SintetizadorKokoro:
    """O Kokoro pelo kokoro-onnx, na CPU, com a voz `bm_daniel` por padrão.

    Na CPU, a GPU fica livre para o Whisper e para os jogos. `nucleos` limita
    quantos núcleos ele usa; o padrão do onnxruntime é usar todos.
    """

    def __init__(
        self,
        pasta_do_modelo: Path,
        voz: str = "bm_daniel",
        velocidade: float = 1.0,
        nucleos: int | None = None,
    ) -> None:
        import onnxruntime
        from kokoro_onnx import Kokoro

        inicio = time.perf_counter()
        opcoes = onnxruntime.SessionOptions()
        if nucleos:
            opcoes.intra_op_num_threads = nucleos
        sessao = onnxruntime.InferenceSession(
            str(pasta_do_modelo / "kokoro-v1.0.onnx"),
            sess_options=opcoes,
            providers=["CPUExecutionProvider"],
        )
        self._kokoro = Kokoro.from_session(
            sessao, str(pasta_do_modelo / "voices-v1.0.bin")
        )
        if voz not in self._kokoro.get_voices():
            raise ValueError(f"Voz {voz!r} não existe no Kokoro.")
        self.voz = voz
        self.velocidade = velocidade
        self._sintetizar("aquecer", "en")
        log.info("Kokoro pronto em %.1f s, voz %s", time.perf_counter() - inicio, voz)

    def falar(self, texto: str, idioma: Idioma) -> Fala:
        preparado = preparar(texto, idioma)
        inicio = time.perf_counter()
        audio, taxa = self._sintetizar(preparado, idioma)
        return Fala(audio, taxa, preparado, time.perf_counter() - inicio)

    def _sintetizar(self, texto: str, idioma: Idioma) -> tuple[np.ndarray, int]:
        audio, taxa = self._kokoro.create(
            texto, voice=self.voz, speed=self.velocidade, lang=SOTAQUE[idioma]
        )
        return audio.astype(np.float32), taxa


def falar_por_frases(
    sintetizador: Sintetizador, texto: str, idioma: Idioma
) -> Iterator[Fala]:
    """Gera a voz frase por frase: a primeira fica pronta bem antes do texto todo.

    Na T09, o cliente começa a tocar a primeira frase enquanto as outras ainda
    estão sendo geradas.
    """
    for frase in dividir_em_frases(texto):
        yield sintetizador.falar(frase, idioma)
