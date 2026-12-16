"""Transforma o áudio do pedido em texto com o faster-whisper, na GPU."""

import glob
import logging
import os
import sys
import time
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from ignis_cerebro.gpu import MonitorDeGpu
from ignis_cerebro.preparo import Idioma

log = logging.getLogger(__name__)

TAXA = 16_000


class GpuOcupada(Exception):
    """A GPU está ocupada por outro programa, e o Ignis não vai disputar com ele."""


@dataclass(frozen=True)
class Transcricao:
    texto: str
    segundos: float
    """Quanto tempo a transcrição levou."""
    duracao_do_audio: float
    idioma: Idioma = "pt"
    """Em que idioma o pedido foi feito: a resposta vem no mesmo (D67)."""


class Transcritor(Protocol):
    def transcrever(self, audio: np.ndarray) -> Transcricao: ...


def _registrar_bibliotecas_da_nvidia() -> None:
    """No Windows, as DLLs da NVIDIA instaladas pelo pip precisam ser apontadas."""
    if sys.platform != "win32":
        return
    try:
        import nvidia
    except ImportError:
        return
    for pasta in glob.glob(os.path.join(list(nvidia.__path__)[0], "*", "bin")):
        os.add_dll_directory(pasta)


class TranscritorWhisper:
    """O Whisper large-v3-turbo na GPU, compactado (int8_float16).

    A dica "Ignis" faz o Whisper escrever o nome certo, o que a conferência do
    chamado precisa. O modelo é aquecido ao carregar, porque a primeira
    transcrição é bem mais lenta que as outras.

    O idioma é detectado pelo próprio Whisper e restrito a português ou inglês.
    A detecção custa uma passada a mais do modelo pelo áudio.
    """

    def __init__(
        self,
        pasta_do_modelo: Path,
        monitor: MonitorDeGpu | None = None,
        dispositivo: str = "cuda",
        tipo: str = "int8_float16",
    ) -> None:
        _registrar_bibliotecas_da_nvidia()
        from faster_whisper import WhisperModel

        inicio = time.perf_counter()
        self._modelo = WhisperModel(
            str(pasta_do_modelo), device=dispositivo, compute_type=tipo
        )
        self._monitor = monitor
        self._transcrever(np.zeros(TAXA, dtype=np.float32), "pt")
        log.info("Whisper pronto em %.1f s", time.perf_counter() - inicio)

    def transcrever(self, audio: np.ndarray) -> Transcricao:
        if self._monitor is not None and self._monitor.ocupada():
            raise GpuOcupada(
                "A GPU está ocupada por outro programa. "
                "O Ignis não vai transcrever agora."
            )
        inicio = time.perf_counter()
        if self._monitor is None:
            texto, idioma = self._transcrever(audio)
        else:
            with self._monitor.trabalhando():
                texto, idioma = self._transcrever(audio)
        return Transcricao(
            texto=texto,
            segundos=time.perf_counter() - inicio,
            duracao_do_audio=len(audio) / TAXA,
            idioma=idioma,
        )

    def _transcrever(
        self, audio: np.ndarray, idioma: Idioma | None = None
    ) -> tuple[str, Idioma]:
        trechos, info = self._modelo.transcribe(
            audio,
            language=idioma,
            beam_size=1,
            hotwords="Ignis",
            condition_on_previous_text=False,
            without_timestamps=True,
            vad_filter=False,
        )
        texto = " ".join(trecho.text.strip() for trecho in trechos).strip()
        if idioma is not None:
            return texto, idioma
        if info.language in ("pt", "en"):
            return texto, info.language
        # Detectou outro idioma: escolhe o mais provável entre os dois e refaz.
        chances = dict(info.all_language_probs or [])
        escolhido: Idioma = (
            "en" if chances.get("en", 0) > chances.get("pt", 0) else "pt"
        )
        log.info("Idioma %s detectado; transcrevendo como %s", info.language, escolhido)
        return self._transcrever(audio, escolhido)


def ler_wav(arquivo: Path) -> np.ndarray:
    """Lê um WAV de 16 kHz, mono e 16 bits, o formato que o cliente salva.

    O arquivo é lido aqui, e não pelo faster-whisper: a leitura dele quebrou
    com a versão nova da biblioteca de áudio (PyAV) num teste.
    """
    with wave.open(str(arquivo)) as wav:
        formato = (wav.getframerate(), wav.getnchannels(), wav.getsampwidth())
        if formato != (TAXA, 1, 2):
            raise ValueError(
                f"{arquivo.name}: esperado 16 kHz, mono e 16 bits; veio "
                f"{formato[0]} Hz, {formato[1]} canal(is) e {8 * formato[2]} bits."
            )
        dados = wav.readframes(wav.getnframes())
    return np.frombuffer(dados, dtype=np.int16).astype(np.float32) / 32768
