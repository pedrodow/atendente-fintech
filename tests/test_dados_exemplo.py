"""Testes do gerador de dados de exemplo."""

from datetime import datetime

import pytest

from app import banco, consultas, dados_exemplo

HOJE = datetime(2026, 12, 13, 18, 0)


@pytest.fixture
def conexao(tmp_path):
    conexao = banco.conectar(tmp_path / "teste.db")
    banco.criar_tabelas(conexao)
    yield conexao
    conexao.close()


def test_gera_60_conversas_de_exemplo_todas_classificadas(conexao):
    dados_exemplo.gerar(conexao, hoje=HOJE)

    total = consultas.totais(conexao)
    classificadas = conexao.execute("SELECT COUNT(*) FROM classificacoes").fetchone()[0]
    assert total["conversas"] == total["conversas_exemplo"] == 60
    assert classificadas == 60


def test_datas_ficam_nos_ultimos_14_dias_e_nunca_no_futuro(conexao):
    dados_exemplo.gerar(conexao, hoje=HOJE)

    primeira, ultima = conexao.execute("SELECT MIN(iniciada_em), MAX(iniciada_em) FROM conversas").fetchone()
    assert primeira >= "2026-11-30"
    assert ultima <= HOJE.isoformat()


def test_mesma_semente_gera_os_mesmos_dados(tmp_path):
    resultados = []
    for nome in ("a.db", "b.db"):
        conexao = banco.conectar(tmp_path / nome)
        banco.criar_tabelas(conexao)
        dados_exemplo.gerar(conexao, hoje=HOJE)
        resultados.append(consultas.conversas_por_categoria(conexao).to_dict())
        conexao.close()

    assert resultados[0] == resultados[1]


def test_popular_se_vazio_so_gera_uma_vez(conexao):
    assert dados_exemplo.popular_se_vazio(conexao) is True
    assert dados_exemplo.popular_se_vazio(conexao) is False
    assert consultas.totais(conexao)["conversas"] == 60
