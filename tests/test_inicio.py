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

# Caminho absoluto: o AppTest procuraria "Inicio.py" dentro de tests/.
PAGINA_INICIAL = Path(__file__).resolve().parent.parent / "Inicio.py"

# O padrão do AppTest é 3 s. A primeira renderização com streaming carrega
# módulos e passa disso em máquinas lentas (como a do CI); 10 s dá folga.
TEMPO_LIMITE = 10


@pytest.fixture
def banco_teste(monkeypatch, tmp_path):
    """Troca o atendimento.db por um banco temporário durante o teste."""
    caminho = tmp_path / "atendimento.db"
    monkeypatch.setattr(config, "CAMINHO_BANCO", caminho)
    return caminho


def abrir_app():
    return AppTest.from_file(str(PAGINA_INICIAL), default_timeout=TEMPO_LIMITE).run()


def mensagens_no_banco(caminho):
    with sqlite3.connect(caminho) as conexao:
        return conexao.execute("SELECT conversa_id, autor, texto FROM mensagens ORDER BY id").fetchall()


def test_pagina_abre_sem_erro_e_cria_o_banco(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)

    app = abrir_app()

    assert not app.exception
    assert "Banco Ipê" in app.title[0].value
    assert "Modo demonstração" in app.info[0].value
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
    app = abrir_app()

    app.chat_input[0].set_value("E à noite?").run()

    salvas = mensagens_no_banco(banco_teste)
    assert salvas[1][1:] == ("atendente", "O limite noturno é R$ 1.000,00.")


def test_erro_da_api_cai_no_modo_demo_com_aviso(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", False)

    def responder_sem_internet(historico):
        raise anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com"))
        yield  # torna a função um gerador, como a de verdade

    monkeypatch.setattr(atendente, "responder", responder_sem_internet)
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
