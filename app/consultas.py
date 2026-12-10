"""TODAS as consultas SQL do painel. Uma função por métrica.

Cada função recebe a conexão, roda um SQL escrito à mão e devolve um
DataFrame do pandas (uma tabela), pronto para virar gráfico ou tabela.
Acima de cada SQL está a pergunta de negócio que ele responde.
"""

import sqlite3

import pandas as pd


def totais(conexao: sqlite3.Connection) -> dict:
    """Pergunta: qual o tamanho do atendimento, e quanto disso é dado de exemplo?"""
    sql = """
        SELECT
            (SELECT COUNT(*) FROM conversas) AS conversas,
            (SELECT COUNT(*) FROM mensagens) AS mensagens,
            (SELECT SUM(CASE WHEN origem = 'exemplo' THEN 1 ELSE 0 END) FROM conversas) AS conversas_exemplo
    """
    linha = pd.read_sql_query(sql, conexao).iloc[0]
    # SUM de zero linhas devolve NULL no SQL (None/NaN no pandas): tratamos como 0.
    return {
        "conversas": int(linha["conversas"]),
        "mensagens": int(linha["mensagens"]),
        "conversas_exemplo": int(linha["conversas_exemplo"] or 0),
    }


def conversas_por_categoria(conexao: sqlite3.Connection) -> pd.DataFrame:
    """Pergunta: quais assuntos geram mais atendimento?"""
    sql = """
        SELECT categoria, COUNT(*) AS conversas
        FROM classificacoes
        GROUP BY categoria
        ORDER BY conversas DESC, categoria
    """
    return pd.read_sql_query(sql, conexao)


def distribuicao_sentimento(conexao: sqlite3.Connection) -> pd.DataFrame:
    """Pergunta: como os clientes se sentem? Quantos e que % em cada sentimento?"""
    sql = """
        SELECT
            sentimento,
            COUNT(*) AS conversas,
            ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM classificacoes), 1) AS percentual
        FROM classificacoes
        GROUP BY sentimento
        ORDER BY CASE sentimento
            WHEN 'positivo' THEN 1
            WHEN 'neutro'   THEN 2
            WHEN 'negativo' THEN 3
        END
    """
    # 100.0 (e não 100): força conta com decimais. 100 * 3 / 7 daria 42 (divisão inteira).
    return pd.read_sql_query(sql, conexao)


def percentual_negativo(conexao: sqlite3.Connection) -> float:
    """Pergunta: que % das conversas tem cliente insatisfeito?"""
    sql = """
        SELECT ROUND(
            100.0 * SUM(CASE WHEN sentimento = 'negativo' THEN 1 ELSE 0 END) / COUNT(*),
            1
        ) AS percentual
        FROM classificacoes
    """
    valor = pd.read_sql_query(sql, conexao).iloc[0]["percentual"]
    # Sem conversas, COUNT(*) = 0 e a divisão dá NULL no SQLite: mostramos 0.
    return 0.0 if pd.isna(valor) else float(valor)


def conversas_por_prioridade(conexao: sqlite3.Connection) -> pd.DataFrame:
    """Pergunta: quanto do volume é urgente e quanto pode esperar?"""
    sql = """
        SELECT prioridade, COUNT(*) AS conversas
        FROM classificacoes
        GROUP BY prioridade
        ORDER BY CASE prioridade
            WHEN 'baixa'   THEN 1
            WHEN 'media'   THEN 2
            WHEN 'alta'    THEN 3
            WHEN 'urgente' THEN 4
        END
    """
    # O ORDER BY com CASE coloca na ordem de gravidade, não em ordem alfabética
    # (que daria alta, baixa, media, urgente).
    return pd.read_sql_query(sql, conexao)


def fila_atendimento_humano(conexao: sqlite3.Connection) -> pd.DataFrame:
    """Pergunta: quais conversas um atendente humano precisa pegar agora, e em que ordem?"""
    sql = """
        SELECT
            c.id AS conversa,
            c.iniciada_em,
            cl.categoria,
            cl.prioridade,
            cl.resumo
        FROM conversas AS c
        JOIN classificacoes AS cl ON cl.conversa_id = c.id
        WHERE cl.precisa_humano = 1 OR cl.prioridade = 'urgente'
        ORDER BY
            CASE cl.prioridade WHEN 'urgente' THEN 1 WHEN 'alta' THEN 2 WHEN 'media' THEN 3 ELSE 4 END,
            c.iniciada_em DESC
    """
    # JOIN: a data está em "conversas" e a prioridade em "classificacoes";
    # o JOIN liga as duas tabelas pelo id da conversa.
    return pd.read_sql_query(sql, conexao)


def volume_por_dia(conexao: sqlite3.Connection) -> pd.DataFrame:
    """Pergunta: quantas conversas começam por dia? O volume está subindo?"""
    sql = """
        SELECT date(iniciada_em) AS dia, COUNT(*) AS conversas
        FROM conversas
        GROUP BY date(iniciada_em)
        ORDER BY dia
    """
    # date() corta '2026-12-10T14:30:00' em '2026-12-10', para agrupar por dia.
    return pd.read_sql_query(sql, conexao)


def ultimas_conversas(conexao: sqlite3.Connection, categoria: str | None = None, limite: int = 20) -> pd.DataFrame:
    """Pergunta: o que os clientes falaram por último? (com filtro opcional por categoria)"""
    sql = """
        SELECT
            c.id AS conversa,
            c.iniciada_em,
            cl.categoria,
            cl.prioridade,
            cl.sentimento,
            COUNT(m.id) AS mensagens,
            cl.resumo
        FROM conversas AS c
        JOIN classificacoes AS cl ON cl.conversa_id = c.id
        LEFT JOIN mensagens AS m ON m.conversa_id = c.id
        WHERE (? IS NULL OR cl.categoria = ?)
        GROUP BY c.id
        ORDER BY c.iniciada_em DESC, c.id DESC
        LIMIT ?
    """
    # "c.id DESC" desempata conversas que começaram no mesmo minuto.
    # Filtro opcional SEM montar SQL com f-string: se categoria for None,
    # "? IS NULL" é verdadeiro e o filtro é ignorado; senão, filtra pela categoria.
    return pd.read_sql_query(sql, conexao, params=(categoria, categoria, limite))
