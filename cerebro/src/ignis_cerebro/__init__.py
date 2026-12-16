"""Cérebro do Ignis."""

import argparse
import logging
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ignis-cerebro", description="Cérebro do Ignis."
    )
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("baixar-modelos", help="Baixa e confere os modelos do cérebro.")
    transcrever = comandos.add_parser(
        "transcrever",
        help="Transcreve WAVs, como os salvos por `ignis-pc escutar --depurar`.",
    )
    transcrever.add_argument("arquivos", nargs="+", type=Path)
    gpu = comandos.add_parser(
        "gpu", help="Mostra o uso da GPU a cada segundo, para calibrar o limite."
    )
    gpu.add_argument(
        "--limite", type=float, default=60.0, help="Porcentagem (padrão: 60)."
    )
    falar = comandos.add_parser(
        "falar", help="Fala um texto com a voz do Ignis, frase por frase."
    )
    falar.add_argument("texto")
    falar.add_argument("--idioma", choices=["pt", "en"], default="pt")
    falar.add_argument("--voz", default="bm_daniel", help="Voz do Kokoro.")
    falar.add_argument("--salvar", type=Path, help="Grava a fala neste WAV.")
    argumentos = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("faster_whisper").setLevel(logging.WARNING)

    if argumentos.comando == "baixar-modelos":
        return _baixar_modelos()
    if argumentos.comando == "transcrever":
        return _transcrever(argumentos.arquivos)
    if argumentos.comando == "gpu":
        return _gpu(argumentos.limite)
    if argumentos.comando == "falar":
        return _falar(
            argumentos.texto, argumentos.idioma, argumentos.voz, argumentos.salvar
        )
    return 0


def _baixar_modelos() -> int:
    from ignis_cerebro.modelos import TODOS, ErroDeModelo, baixar

    for modelo in TODOS:
        try:
            baixar(modelo)
        except (ErroDeModelo, OSError) as erro:
            logging.error("%s", erro)
            return 1
    return 0


def _transcrever(arquivos: list[Path]) -> int:
    from ignis_cerebro.conferencia import conferir_chamado
    from ignis_cerebro.gpu import MonitorDeGpu, leitor_nvml
    from ignis_cerebro.modelos import WHISPER_TURBO, caminho, esta_baixado
    from ignis_cerebro.transcricao import GpuOcupada, TranscritorWhisper, ler_wav

    if not esta_baixado(WHISPER_TURBO):
        logging.error("Modelo não baixado. Rode `uv run ignis-cerebro baixar-modelos`.")
        return 1
    monitor = MonitorDeGpu(leitor_nvml())
    monitor.iniciar()
    try:
        transcritor = TranscritorWhisper(caminho(WHISPER_TURBO), monitor)
        for arquivo in arquivos:
            try:
                resultado = transcritor.transcrever(ler_wav(arquivo))
            except GpuOcupada as aviso:
                print(f"{arquivo.name}: {aviso}")
                continue
            except (OSError, ValueError) as erro:
                print(f"{arquivo.name}: {erro}")
                continue
            if arquivo.stem.endswith("_conversa"):
                # Na conversa o nome é dispensado, então não há o que conferir (D48).
                pedido = resultado.texto
            else:
                pedido = conferir_chamado(resultado.texto)
            if pedido is None:
                conferencia = "sem 'Ignis' no começo: seria descartado"
            elif not pedido:
                conferencia = "chamado sem pedido"
            else:
                conferencia = f"pedido: {pedido!r}"
            print(
                f"{arquivo.name}: {resultado.duracao_do_audio:.1f} s de áudio "
                f"em {1000 * resultado.segundos:.0f} ms\n"
                f"  idioma: {resultado.idioma}\n"
                f"  texto: {resultado.texto!r}\n  {conferencia}"
            )
    finally:
        monitor.parar()
    return 0


def _gpu(limite: float) -> int:
    from ignis_cerebro.gpu import MonitorDeGpu, acompanhar_no_terminal, leitor_nvml

    monitor = MonitorDeGpu(leitor_nvml(), limite=limite)
    if not monitor.disponivel:
        return 1
    monitor.iniciar()
    print("Abra o jogo e veja a média. Ctrl+C para sair.")
    try:
        acompanhar_no_terminal(monitor)
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        monitor.parar()
    return 0


if __name__ == "__main__":
    sys.exit(main())


def _falar(texto: str, idioma: str, voz: str, salvar: Path | None) -> int:
    import numpy as np

    from ignis_cerebro.modelos import KOKORO, caminho, esta_baixado
    from ignis_cerebro.voz import SintetizadorKokoro, falar_por_frases

    if not esta_baixado(KOKORO):
        logging.error("Modelo não baixado. Rode `uv run ignis-cerebro baixar-modelos`.")
        return 1
    try:
        sintetizador = SintetizadorKokoro(caminho(KOKORO), voz=voz)
    except ValueError as erro:
        logging.error("%s", erro)
        return 1

    falas = []
    for numero, fala in enumerate(falar_por_frases(sintetizador, texto, idioma), 1):
        print(
            f"frase {numero}: {fala.duracao:.1f} s de fala em "
            f"{1000 * fala.segundos:.0f} ms | {fala.texto!r}"
        )
        falas.append(fala)
    if not falas:
        return 0
    wav = wav_em_bytes(np.concatenate([fala.audio for fala in falas]), falas[0].taxa)
    if salvar:
        salvar.write_bytes(wav)
        print(f"salvo em {salvar}")
    if sys.platform == "win32":
        import winsound

        winsound.PlaySound(wav, winsound.SND_MEMORY)
    elif not salvar:
        print("Fora do Windows, use --salvar para ouvir o resultado.")
    return 0


def wav_em_bytes(audio, taxa: int) -> bytes:
    """Áudio float32 entre -1 e 1 -> WAV mono de 16 bits, na memória."""
    import io
    import wave

    import numpy as np

    memoria = io.BytesIO()
    with wave.open(memoria, "wb") as saida:
        saida.setnchannels(1)
        saida.setsampwidth(2)
        saida.setframerate(taxa)
        saida.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    return memoria.getvalue()
