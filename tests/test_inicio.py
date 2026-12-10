"""Testes da página do chat, sem navegador e sem chamar a API.

O AppTest do Streamlit executa o Inicio.py como se fosse um navegador:
dá para digitar no chat, clicar em botões e ler o que apareceu na tela.
"""

import sqlite3
from pathlib import Path

import anthropic
import httpx2
import pytest
from streamlit.testing.v1 import AppTest

from app import atendente, config
from app.modelos import Classificacao

# Caminho absoluto: o AppTest procuraria "Inicio.py" dentro de tests/.
PAGINA_INICIAL = Path(__file__).resolve().parent.parent / "Inicio.py"

# O padrão do AppTest é 3 s. A primeira renderização com streaming carrega
# módulos e passa disso em máquinas lentas (como a do CI); 10 s dá folga.
TEMPO_LIMITE = 10


@pytest.fixture(autouse=True)
def proibe_api_real(monkeypatch):
    """Roda em TODO teste deste arquivo: se algum código chamar a API de
    verdade sem o teste ter trocado a função por uma falsa, o teste falha.

    O AppTest roda a página em outra thread e engole erros lançados lá dentro,
    então anotamos cada chamada e conferimos no fim do teste.
    """
    chamadas = []

    def chamada_proibida(*args, **kwargs):
        chamadas.append("API real")
        raise RuntimeError("O teste tentou chamar a API real.")

    monkeypatch.setattr(atendente, "responder", chamada_proibida)
    monkeypatch.setattr(atendente, "classificar", chamada_proibida)
    yield
    assert not chamadas, "O teste tentou chamar a API real."


@pytest.fixture
def banco_teste(monkeypatch, tmp_path):
    """Troca o atendimento.db por um banco temporário durante o teste."""
    caminho = tmp_path / "atendimento.db"
    monkeypatch.setattr(config, "CAMINHO_BANCO", caminho)
    # Sem dados de exemplo: cada teste começa com o banco vazio.
    monkeypatch.setattr(config, "GERAR_DADOS_EXEMPLO", False)
    return caminho


def abrir_app():
    return AppTest.from_file(str(PAGINA_INICIAL), default_timeout=TEMPO_LIMITE).run()


def mensagens_no_banco(caminho):
    with sqlite3.connect(caminho) as conexao:
        return conexao.execute("SELECT conversa_id, autor, texto FROM mensagens ORDER BY id").fetchall()


def classificacoes_no_banco(caminho):
    with sqlite3.connect(caminho) as conexao:
        return conexao.execute(
            "SELECT conversa_id, categoria, prioridade, precisa_humano, modo FROM classificacoes"
        ).fetchall()


def textos_html(app):
    """Junta o HTML de todos os st.html da página principal (cabeçalho, estilo...)."""
    return " ".join(elemento.value for elemento in app.main.html)


def erro_de_conexao():
    return anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com"))


CLASSIFICACAO_FALSA = Classificacao(
    categoria="pix", prioridade="baixa", sentimento="neutro", precisa_humano=False, resumo="Dúvida sobre limite."
)


def test_pagina_abre_sem_erro_e_cria_o_banco(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)

    app = abrir_app()

    assert not app.exception
    cabecalho = textos_html(app)
    assert "Banco Lume" in cabecalho
    assert "Modo demonstração" in cabecalho
    assert banco_teste.exists()


def test_conversa_no_modo_demo_e_salva_no_banco(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)
    app = abrir_app()

    app.chat_input[0].set_value("Qual o limite do Pix?").run()

    salvas = mensagens_no_banco(banco_teste)
    assert not app.exception
    assert [autor for _, autor, _ in salvas] == ["cliente", "atendente"]
    assert "R$ 5.000,00" in salvas[1][2]


def test_resposta_da_ia_em_streaming_e_salva_inteira(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", False)

    # Troca a chamada à API por um gerador falso: o teste não gasta crédito.
    def responder_falso(historico):
        yield "O limite "
        yield "noturno é R$ 1.000,00."

    monkeypatch.setattr(atendente, "responder", responder_falso)
    monkeypatch.setattr(atendente, "classificar", lambda historico: CLASSIFICACAO_FALSA)
    app = abrir_app()

    app.chat_input[0].set_value("E à noite?").run()

    salvas = mensagens_no_banco(banco_teste)
    assert salvas[1][1:] == ("atendente", "O limite noturno é R$ 1.000,00.")
    assert classificacoes_no_banco(banco_teste)[0][1:] == ("pix", "baixa", 0, "ia")


def test_erro_da_api_cai_no_modo_demo_com_aviso(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", False)

    def responder_sem_internet(historico):
        raise erro_de_conexao()
        yield  # torna a função um gerador, como a de verdade

    def classificar_sem_internet(historico):
        raise erro_de_conexao()

    monkeypatch.setattr(atendente, "responder", responder_sem_internet)
    monkeypatch.setattr(atendente, "classificar", classificar_sem_internet)
    app = abrir_app()

    app.chat_input[0].set_value("Qual o limite do Pix?").run()

    salvas = mensagens_no_banco(banco_teste)
    assert "Não foi possível conectar" in app.warning[0].value
    assert "R$ 5.000,00" in salvas[1][2]


def test_limite_de_mensagens_desliga_o_chat(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)
    app = AppTest.from_file(str(PAGINA_INICIAL), default_timeout=TEMPO_LIMITE)
    app.session_state["mensagens"] = []
    app.session_state["conversa_id"] = None
    app.session_state["enviadas"] = config.MAX_MENSAGENS_POR_SESSAO

    app.run()

    assert app.chat_input[0].disabled
    assert "limite" in app.info[-1].value


def test_nova_conversa_limpa_a_tela_e_cria_outra_conversa(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)
    app = abrir_app()
    app.chat_input[0].set_value("Oi").run()

    app.sidebar.button[0].click().run()
    assert app.session_state["mensagens"] == []

    app.chat_input[0].set_value("Qual o limite do Pix?").run()

    conversas = {conversa_id for conversa_id, _, _ in mensagens_no_banco(banco_teste)}
    assert len(conversas) == 2


# --- Classificação ---


def test_golpe_no_modo_demo_e_classificado_como_fraude_urgente(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)
    app = abrir_app()

    app.chat_input[0].set_value("Caí num golpe, usaram meu cartão").run()

    assert classificacoes_no_banco(banco_teste)[0][1:] == ("fraude_seguranca", "urgente", 1, "demo")
    ficha = app.sidebar.html[0].value
    assert "Fraude e segurança" in ficha
    assert "Urgente" in ficha


def test_conversa_e_reclassificada_sem_duplicar_linha(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)
    app = abrir_app()

    app.chat_input[0].set_value("Qual o limite do Pix?").run()
    app.chat_input[0].set_value("Acho que caí num golpe").run()

    classificacoes = classificacoes_no_banco(banco_teste)
    assert len(classificacoes) == 1  # upsert: atualizou, não duplicou
    assert classificacoes[0][1] == "fraude_seguranca"


def test_classificacao_com_erro_da_api_usa_as_regras(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", False)

    def responder_falso(historico):
        yield "Bloqueie o cartão agora."

    def classificar_sem_internet(historico):
        raise erro_de_conexao()

    monkeypatch.setattr(atendente, "responder", responder_falso)
    monkeypatch.setattr(atendente, "classificar", classificar_sem_internet)
    app = abrir_app()

    app.chat_input[0].set_value("Caí num golpe").run()

    assert classificacoes_no_banco(banco_teste)[0][1:] == ("fraude_seguranca", "urgente", 1, "demo")


def test_recusa_na_classificacao_usa_as_regras(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", False)

    def responder_falso(historico):
        yield "O limite é R$ 5.000,00 de dia."

    monkeypatch.setattr(atendente, "responder", responder_falso)
    monkeypatch.setattr(atendente, "classificar", lambda historico: None)  # None = recusa
    app = abrir_app()

    app.chat_input[0].set_value("Qual o limite do Pix?").run()

    assert classificacoes_no_banco(banco_teste)[0][4] == "demo"


# --- Visual ---


def test_botao_de_sugestao_envia_a_pergunta(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)
    app = abrir_app()

    sugestao = next(botao for botao in app.button if botao.label == "Acho que caí num golpe")
    sugestao.click().run()

    assert mensagens_no_banco(banco_teste)[0] == (1, "cliente", "Acho que caí num golpe")
    assert classificacoes_no_banco(banco_teste)[0][1] == "fraude_seguranca"
    # Com a conversa começada, as sugestões somem.
    assert not any(botao.label == "Acho que caí num golpe" for botao in app.button)


def test_fala_do_cliente_nao_vira_html_na_ficha(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)
    app = abrir_app()

    app.chat_input[0].set_value("<img src=x onerror=alert(1)> meu pix").run()

    ficha = app.sidebar.html[0].value
    assert "<img" not in ficha
    assert "&lt;img" in ficha
