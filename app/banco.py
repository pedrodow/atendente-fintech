"""Acesso ao banco SQLite: criação das tabelas e funções de gravar e ler.

Todo SQL é escrito à mão (sem ORM) e usa parâmetros "?".
Nunca montamos SQL juntando texto com f-string: o texto do cliente poderia
conter um comando SQL (SQL injection). Com "?", o SQLite trata o valor
sempre como dado, nunca como comando.
"""

import sqlite3
from datetime import datetime

from app import config

SQL_CRIAR_TABELAS = """
CREATE TABLE IF NOT EXISTS conversas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    iniciada_em   TEXT NOT NULL,               -- data/hora ISO 8601
    origem        TEXT NOT NULL DEFAULT 'chat' -- 'chat' ou 'exemplo'
);

CREATE TABLE IF NOT EXISTS mensagens (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    conversa_id  INTEGER NOT NULL REFERENCES conversas(id),
    autor        TEXT NOT NULL CHECK (autor IN ('cliente', 'atendente')),
    texto        TEXT NOT NULL,
    criada_em    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS classificacoes (
    conversa_id     INTEGER PRIMARY KEY REFERENCES conversas(id),
    categoria       TEXT NOT NULL,
    prioridade      TEXT NOT NULL,
    sentimento      TEXT NOT NULL,
    precisa_humano  INTEGER NOT NULL,          -- 0 ou 1
    resumo          TEXT NOT NULL,
    modo            TEXT NOT NULL,             -- 'ia' ou 'demo'
    atualizada_em   TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_mensagens_conversa ON mensagens(conversa_id);
"""


def agora() -> str:
    """Data e hora atual no formato ISO 8601 (ex.: 2026-12-11T14:30:00)."""
    return datetime.now().isoformat(timespec="seconds")


def conectar(caminho=None) -> sqlite3.Connection:
    """Abre o banco (o SQLite cria o arquivo se ele não existir).

    Sem caminho, usa o atendimento.db do projeto. O caminho é lido aqui dentro
    (e não no padrão do parâmetro) para os testes poderem trocá-lo.
    """
    conexao = sqlite3.connect(caminho or config.CAMINHO_BANCO)
    # Por padrão o SQLite NÃO checa chave estrangeira; é preciso ligar
    # em cada conexão. Assim, uma mensagem não pode apontar para uma
    # conversa que não existe.
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def criar_tabelas(conexao: sqlite3.Connection) -> None:
    """Cria as tabelas se ainda não existirem (pode rodar várias vezes)."""
    conexao.executescript(SQL_CRIAR_TABELAS)


def criar_conversa(conexao: sqlite3.Connection, origem: str = "chat", iniciada_em: str | None = None) -> int:
    """Cria uma conversa nova e devolve o id dela."""
    # "with conexao" faz commit no fim, ou desfaz tudo (rollback) se der erro.
    with conexao:
        cursor = conexao.execute(
            "INSERT INTO conversas (iniciada_em, origem) VALUES (?, ?)",
            (iniciada_em or agora(), origem),
        )
    return cursor.lastrowid


def salvar_mensagem(
    conexao: sqlite3.Connection,
    conversa_id: int,
    autor: str,
    texto: str,
    criada_em: str | None = None,
) -> int:
    """Grava uma mensagem do cliente ou do atendente e devolve o id dela."""
    with conexao:
        cursor = conexao.execute(
            "INSERT INTO mensagens (conversa_id, autor, texto, criada_em) VALUES (?, ?, ?, ?)",
            (conversa_id, autor, texto, criada_em or agora()),
        )
    return cursor.lastrowid


def salvar_classificacao(
    conexao: sqlite3.Connection,
    conversa_id: int,
    categoria: str,
    prioridade: str,
    sentimento: str,
    precisa_humano: bool,
    resumo: str,
    modo: str,
    atualizada_em: str | None = None,
) -> None:
    """Grava a classificação da conversa; se já existir, atualiza (upsert).

    A conversa é reclassificada a cada mensagem nova do cliente, então cada
    conversa tem sempre uma única linha, com a classificação mais recente.
    """
    with conexao:
        conexao.execute(
            """
            INSERT INTO classificacoes
                (conversa_id, categoria, prioridade, sentimento,
                 precisa_humano, resumo, modo, atualizada_em)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(conversa_id) DO UPDATE SET
                categoria      = excluded.categoria,
                prioridade     = excluded.prioridade,
                sentimento     = excluded.sentimento,
                precisa_humano = excluded.precisa_humano,
                resumo         = excluded.resumo,
                modo           = excluded.modo,
                atualizada_em  = excluded.atualizada_em
            """,
            (
                conversa_id,
                categoria,
                prioridade,
                sentimento,
                int(precisa_humano),  # SQLite não tem tipo booleano: 0 ou 1
                resumo,
                modo,
                atualizada_em or agora(),
            ),
        )


def listar_mensagens(conexao: sqlite3.Connection, conversa_id: int) -> list[tuple[str, str]]:
    """Mensagens de uma conversa, na ordem em que foram enviadas: [(autor, texto), ...]."""
    cursor = conexao.execute(
        "SELECT autor, texto FROM mensagens WHERE conversa_id = ? ORDER BY id",
        (conversa_id,),
    )
    return cursor.fetchall()


def buscar_classificacao(conexao: sqlite3.Connection, conversa_id: int) -> dict | None:
    """Classificação atual de uma conversa, ou None se ainda não foi classificada."""
    cursor = conexao.execute(
        """
        SELECT categoria, prioridade, sentimento, precisa_humano, resumo, modo
        FROM classificacoes
        WHERE conversa_id = ?
        """,
        (conversa_id,),
    )
    linha = cursor.fetchone()
    if linha is None:
        return None
    categoria, prioridade, sentimento, precisa_humano, resumo, modo = linha
    return {
        "categoria": categoria,
        "prioridade": prioridade,
        "sentimento": sentimento,
        "precisa_humano": bool(precisa_humano),
        "resumo": resumo,
        "modo": modo,
    }
