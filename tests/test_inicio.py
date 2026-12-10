"""Teste de fumaça: a página principal abre sem erro.

O AppTest do Streamlit executa o Inicio.py como se fosse um navegador,
sem precisar subir o servidor. Assim o CI pega erros de import ou de sintaxe.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from app import config

# Caminho absoluto: o AppTest procuraria "Inicio.py" dentro de tests/.
PAGINA_INICIAL = Path(__file__).resolve().parent.parent / "Inicio.py"


def test_pagina_inicial_abre_sem_erro_e_cria_o_banco(monkeypatch, tmp_path):
    # Sem chave, o app precisa entrar em modo demonstração (e não quebrar).
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    # Banco temporário: o teste não mexe no atendimento.db de verdade.
    banco_teste = tmp_path / "atendimento.db"
    monkeypatch.setattr(config, "CAMINHO_BANCO", banco_teste)

    app = AppTest.from_file(str(PAGINA_INICIAL)).run()

    assert not app.exception
    assert "Banco Ipê" in app.title[0].value
    assert banco_teste.exists()
