"""Testes da página do painel (sem navegador e sem API)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app import config

PAGINA_PAINEL = Path(__file__).resolve().parent.parent / "pages" / "1_Painel.py"


@pytest.fixture
def banco_teste(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CAMINHO_BANCO", tmp_path / "atendimento.db")


def abrir_painel():
    return AppTest.from_file(str(PAGINA_PAINEL), default_timeout=10).run()


def test_painel_com_banco_vazio_gera_exemplos_e_mostra_tudo(banco_teste):
    painel = abrir_painel()

    assert not painel.exception
    metricas = {m.label: m.value for m in painel.metric}
    assert metricas["Conversas"] == "60"
    assert "dados de exemplo" in painel.caption[0].value
    assert len(painel.dataframe) >= 2  # fila para humano + últimas conversas


def test_painel_sem_dados_e_sem_exemplos_avisa(banco_teste, monkeypatch):
    monkeypatch.setattr(config, "GERAR_DADOS_EXEMPLO", False)

    painel = abrir_painel()

    assert not painel.exception
    assert "Ainda não há conversas" in painel.info[0].value


def test_filtro_de_categoria_muda_a_tabela(banco_teste):
    painel = abrir_painel()

    painel.selectbox[0].select("pix").run()

    ultimas = painel.dataframe[-1].value
    assert set(ultimas["categoria"]) == {"Pix"}  # nome de exibição, não o valor do banco
