import pytest

from ignis_cerebro.preparo import dividir_em_frases, preparar


@pytest.mark.parametrize(
    ("texto", "pt", "en"),
    [
        ("R$ 145,90", "145 reais e 90 centavos", "145 reais and 90 centavos"),
        ("R$ 1.250,00", "1250 reais", "1250 reais"),
        ("R$ 3,50", "3 reais e 50 centavos", "3 reais and 50 centavos"),
        ("R$10", "10 reais", "10 reais"),
        ("R$ 1", "1 real", "1 real"),
        ("R$ 0,01", "1 centavo", "1 centavo"),
    ],
)
def test_dinheiro_vira_reais_e_centavos(texto, pt, en):
    assert preparar(texto, "pt") == pt
    assert preparar(texto, "en") == en


@pytest.mark.parametrize(
    ("texto", "pt", "en"),
    [
        ("às 9h", "às 9 horas", "às 9 o'clock"),
        ("às 1h", "às 1 hora", "às 1 o'clock"),
        ("às 21h05", "às 21 e 5", "às 21:05"),
        ("às 14h30", "às 14 e 30", "às 14:30"),
    ],
)
def test_horario_com_h_vira_fala(texto, pt, en):
    assert preparar(texto, "pt") == pt
    assert preparar(texto, "en") == en


def test_nomes_estrangeiros_mudam_so_em_portugues():
    texto = "Ignis tocando no Spotify e no YouTube"
    assert preparar(texto, "pt") == "Ígnis tocando no Spótifai e no Iutúbi"
    assert preparar(texto, "en") == texto


def test_palavra_dentro_de_outra_nao_muda():
    assert preparar("Spotifyzinho e Ignisx", "pt") == "Spotifyzinho e Ignisx"


def test_texto_sem_nada_para_preparar_fica_igual():
    texto = "Pronto, adicionei leite e café na lista de mercado."
    assert preparar(texto, "pt") == texto


def test_divide_em_frases():
    texto = "Você tem duas contas esta semana. A de luz vence na quarta! E a internet?"
    assert dividir_em_frases(texto) == [
        "Você tem duas contas esta semana.",
        "A de luz vence na quarta!",
        "E a internet?",
    ]


def test_frase_curta_junta_com_a_seguinte():
    texto = "Pronto. Adicionei leite e café na lista de mercado."
    assert dividir_em_frases(texto) == [
        "Pronto. Adicionei leite e café na lista de mercado."
    ]


def test_abreviacao_e_numero_com_ponto_nao_dividem():
    texto = (
        "O Sr. Silva ligou sobre a conta de R$ 1.250,00 do condomínio. Retorne hoje."
    )
    assert dividir_em_frases(texto) == [
        "O Sr. Silva ligou sobre a conta de R$ 1.250,00 do condomínio.",
        "Retorne hoje.",
    ]


def test_texto_vazio_nao_tem_frases():
    assert dividir_em_frases("   ") == []
