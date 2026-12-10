"""Teste de fumaça: a página principal abre sem erro.

O AppTest do Streamlit executa o Inicio.py como se fosse um navegador,
sem precisar subir o servidor. Assim o CI pega erros de import ou de sintaxe.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

# Caminho absoluto: o AppTest procuraria "Inicio.py" dentro de tests/.
PAGINA_INICIAL = Path(__file__).resolve().parent.parent / "Inicio.py"


def test_pagina_inicial_abre_sem_erro(monkeypatch):
    # Sem chave, o app precisa entrar em modo demonstração (e não quebrar).
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")

    app = AppTest.from_file(str(PAGINA_INICIAL)).run()

    assert not app.exception
    assert "Banco Ipê" in app.title[0].value
