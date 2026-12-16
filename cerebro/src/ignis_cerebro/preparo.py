"""Prepara o texto da resposta para virar voz.

Quem converte as palavras em sons é o espeak-ng, e ele lê errado alguns
símbolos e palavras ("R$" vira "real dólar", "14h30" vira "quatorze agá
trinta"). As regras daqui reescrevem esses trechos antes da síntese. Elas são
uma rede de segurança: o ideal é a resposta já vir escrita para ser falada.
"""

import re
from typing import Literal

Idioma = Literal["pt", "en"]

# Palavras estrangeiras escritas como soam em português. Cresce conforme
# aparecerem erros de pronúncia.
PRONUNCIA_PT = {
    "Ignis": "Ígnis",
    "Spotify": "Spótifai",
    "YouTube": "Iutúbi",
}

_DINHEIRO = re.compile(r"R\$\s*(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d{1,2}))?")
_HORA = re.compile(r"\b(\d{1,2})h(\d{2})?\b")


def _numero(texto: str) -> int:
    return int(texto.replace(".", ""))


def _dinheiro(idioma: Idioma, achado: re.Match) -> str:
    reais = _numero(achado.group(1))
    centavos = int(achado.group(2).ljust(2, "0")) if achado.group(2) else 0
    partes = [f"{reais} {'real' if reais == 1 else 'reais'}"] if reais else []
    if centavos:
        partes.append(f"{centavos} {'centavo' if centavos == 1 else 'centavos'}")
    # Em inglês também se diz "reais" e "centavos": é o nome da moeda.
    return (" e " if idioma == "pt" else " and ").join(partes) or "0 reais"


def _hora(idioma: Idioma, achado: re.Match) -> str:
    hora = int(achado.group(1))
    minutos = int(achado.group(2)) if achado.group(2) else 0
    if idioma == "pt":
        if minutos == 0:
            return f"{hora} {'hora' if hora == 1 else 'horas'}"
        return f"{hora} e {minutos}"
    if minutos == 0:
        return f"{hora} o'clock"
    return f"{hora}:{minutos:02d}"


def preparar(texto: str, idioma: Idioma) -> str:
    texto = _DINHEIRO.sub(lambda achado: _dinheiro(idioma, achado), texto)
    texto = _HORA.sub(lambda achado: _hora(idioma, achado), texto)
    if idioma == "pt":
        for palavra, como_soa in PRONUNCIA_PT.items():
            texto = re.sub(rf"\b{re.escape(palavra)}\b", como_soa, texto)
    return texto


_ABREVIACOES = {
    "sr",
    "sra",
    "srta",
    "dr",
    "dra",
    "prof",
    "mr",
    "mrs",
    "ms",
    "st",
    "etc",
}
_FIM_DE_FRASE = re.compile(r"(?<=[.!?…])\s+")


def dividir_em_frases(texto: str, minimo: int = 20) -> list[str]:
    """Divide o texto em frases, para gerar a voz de uma de cada vez.

    Frases curtas demais, como "Pronto.", são juntadas à seguinte: o Kokoro
    fala pior em trechos muito curtos. Abreviações como "Sr." não dividem.
    """
    pedacos = [p.strip() for p in _FIM_DE_FRASE.split(texto.strip()) if p.strip()]
    frases: list[str] = []
    for pedaco in pedacos:
        if frases:
            ultima_palavra = frases[-1].rstrip(".").rsplit(maxsplit=1)[-1].lower()
            if ultima_palavra in _ABREVIACOES or len(frases[-1]) < minimo:
                frases[-1] = f"{frases[-1]} {pedaco}"
                continue
        frases.append(pedaco)
    return frases
