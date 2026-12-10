"""Testes das consultas SQL do painel, com dados montados à mão.

Os dados são poucos e conhecidos, para dar para conferir cada número de cabeça:

    conversa | dia        | categoria        | prioridade | sentimento | humano | mensagens
    1        | 2026-12-01 | pix              | baixa      | neutro     | não    | 2
    2        | 2026-12-01 | pix              | media      | negativo   | não    | 2
    3        | 2026-12-02 | fraude_seguranca | urgente    | negativo   | sim    | 4
    4        | 2026-12-03 | cartao           | alta       | positivo   | sim    | 2  (origem 'exemplo')
"""

import pytest

from app import banco, consultas


def criar(conexao, dia, categoria, prioridade, sentimento, humano, mensagens=2, origem="chat"):
    conversa_id = banco.criar_conversa(conexao, origem=origem, iniciada_em=f"{dia}T10:00:00")
    for i in range(mensagens):
        autor = "cliente" if i % 2 == 0 else "atendente"
        banco.salvar_mensagem(conexao, conversa_id, autor, f"mensagem {i}", criada_em=f"{dia}T10:0{i}:00")
    banco.salvar_classificacao(
        conexao, conversa_id, categoria, prioridade, sentimento, humano, f"Resumo {conversa_id}", "demo"
    )
    return conversa_id


@pytest.fixture
def conexao(tmp_path):
    conexao = banco.conectar(tmp_path / "teste.db")
    banco.criar_tabelas(conexao)
    yield conexao
    conexao.close()


@pytest.fixture
def conexao_com_dados(conexao):
    criar(conexao, "2026-12-01", "pix", "baixa", "neutro", False)
    criar(conexao, "2026-12-01", "pix", "media", "negativo", False)
    criar(conexao, "2026-12-02", "fraude_seguranca", "urgente", "negativo", True, mensagens=4)
    criar(conexao, "2026-12-03", "cartao", "alta", "positivo", True, origem="exemplo")
    return conexao


def test_totais(conexao_com_dados):
    assert consultas.totais(conexao_com_dados) == {"conversas": 4, "mensagens": 10, "conversas_exemplo": 1}


def test_totais_com_banco_vazio(conexao):
    assert consultas.totais(conexao) == {"conversas": 0, "mensagens": 0, "conversas_exemplo": 0}


def test_conversas_por_categoria_da_maior_para_a_menor(conexao_com_dados):
    tabela = consultas.conversas_por_categoria(conexao_com_dados)

    # Empate (1 e 1) desempata em ordem alfabética: cartao antes de fraude_seguranca.
    assert list(tabela.itertuples(index=False, name=None)) == [
        ("pix", 2), ("cartao", 1), ("fraude_seguranca", 1)
    ]


def test_distribuicao_sentimento_em_ordem_e_com_percentual(conexao_com_dados):
    tabela = consultas.distribuicao_sentimento(conexao_com_dados)

    assert list(tabela.itertuples(index=False, name=None)) == [
        ("positivo", 1, 25.0), ("neutro", 1, 25.0), ("negativo", 2, 50.0)
    ]


def test_percentual_negativo(conexao_com_dados):
    assert consultas.percentual_negativo(conexao_com_dados) == 50.0


def test_percentual_negativo_com_banco_vazio_nao_quebra(conexao):
    # Sem conversas a divisão seria por zero; o SQLite devolve NULL e mostramos 0.
    assert consultas.percentual_negativo(conexao) == 0.0


def test_prioridade_em_ordem_de_gravidade_e_nao_alfabetica(conexao_com_dados):
    tabela = consultas.conversas_por_prioridade(conexao_com_dados)

    assert tabela["prioridade"].tolist() == ["baixa", "media", "alta", "urgente"]


def test_fila_humano_traz_so_quem_precisa_com_urgente_primeiro(conexao_com_dados):
    tabela = consultas.fila_atendimento_humano(conexao_com_dados)

    assert tabela["conversa"].tolist() == [3, 4]
    assert tabela["prioridade"].tolist() == ["urgente", "alta"]


def test_volume_por_dia_agrupa_pela_data(conexao_com_dados):
    tabela = consultas.volume_por_dia(conexao_com_dados)

    assert list(tabela.itertuples(index=False, name=None)) == [
        ("2026-12-01", 2), ("2026-12-02", 1), ("2026-12-03", 1)
    ]


def test_ultimas_conversas_mais_recentes_primeiro_com_contagem_de_mensagens(conexao_com_dados):
    tabela = consultas.ultimas_conversas(conexao_com_dados)

    # 1 e 2 começaram no mesmo minuto: o desempate é pelo número, maior primeiro.
    assert tabela["conversa"].tolist() == [4, 3, 2, 1]
    assert tabela.set_index("conversa").loc[3, "mensagens"] == 4


def test_ultimas_conversas_filtra_por_categoria(conexao_com_dados):
    tabela = consultas.ultimas_conversas(conexao_com_dados, categoria="pix")

    assert set(tabela["categoria"]) == {"pix"}
    assert len(tabela) == 2


def test_ultimas_conversas_respeita_o_limite(conexao_com_dados):
    assert len(consultas.ultimas_conversas(conexao_com_dados, limite=2)) == 2


def test_filtro_com_sql_malicioso_nao_vaza_dados(conexao_com_dados):
    # Com f-string, isto viraria "... = 'pix' OR '1'='1'" e traria tudo.
    # Com parâmetro "?", é só uma categoria que não existe: zero linhas.
    tabela = consultas.ultimas_conversas(conexao_com_dados, categoria="pix' OR '1'='1")

    assert len(tabela) == 0
