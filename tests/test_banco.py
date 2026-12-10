"""Testes do banco. Cada teste usa um arquivo .db temporário e descartável,
então nunca mexem no atendimento.db de verdade."""

import sqlite3

import pytest

from app import banco


@pytest.fixture
def conexao(tmp_path):
    # tmp_path é uma pasta temporária que o pytest cria e apaga sozinho.
    conexao = banco.conectar(tmp_path / "teste.db")
    banco.criar_tabelas(conexao)
    yield conexao
    conexao.close()


def test_cria_as_tres_tabelas(conexao):
    cursor = conexao.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
    tabelas = [linha[0] for linha in cursor.fetchall()]

    assert {"conversas", "mensagens", "classificacoes"} <= set(tabelas)


def test_criar_tabelas_pode_rodar_duas_vezes(conexao):
    # O app chama criar_tabelas toda vez que abre; não pode dar erro.
    banco.criar_tabelas(conexao)


def test_salva_e_lista_mensagens_na_ordem(conexao):
    conversa_id = banco.criar_conversa(conexao)
    banco.salvar_mensagem(conexao, conversa_id, "cliente", "Qual o limite do Pix?")
    banco.salvar_mensagem(conexao, conversa_id, "atendente", "Até R$ 5.000,00 de dia.")

    mensagens = banco.listar_mensagens(conexao, conversa_id)

    assert mensagens == [
        ("cliente", "Qual o limite do Pix?"),
        ("atendente", "Até R$ 5.000,00 de dia."),
    ]


def test_mensagens_de_conversas_diferentes_nao_se_misturam(conexao):
    primeira = banco.criar_conversa(conexao)
    segunda = banco.criar_conversa(conexao)
    banco.salvar_mensagem(conexao, primeira, "cliente", "Oi")

    assert banco.listar_mensagens(conexao, segunda) == []


def test_autor_invalido_e_recusado(conexao):
    conversa_id = banco.criar_conversa(conexao)

    # O CHECK da tabela só aceita 'cliente' ou 'atendente'.
    with pytest.raises(sqlite3.IntegrityError):
        banco.salvar_mensagem(conexao, conversa_id, "robo", "Olá")


def test_mensagem_de_conversa_inexistente_e_recusada(conexao):
    # Só funciona porque ligamos PRAGMA foreign_keys = ON em conectar().
    with pytest.raises(sqlite3.IntegrityError):
        banco.salvar_mensagem(conexao, 999, "cliente", "Olá")


def test_texto_com_sql_e_salvo_como_texto(conexao):
    # Por usarmos parâmetros "?", isto é gravado como texto comum,
    # e a tabela continua existindo (não há SQL injection).
    texto_malicioso = "'); DROP TABLE mensagens; --"
    conversa_id = banco.criar_conversa(conexao)
    banco.salvar_mensagem(conexao, conversa_id, "cliente", texto_malicioso)

    assert banco.listar_mensagens(conexao, conversa_id) == [("cliente", texto_malicioso)]


def test_classificacao_e_atualizada_e_nao_duplicada(conexao):
    conversa_id = banco.criar_conversa(conexao)
    banco.salvar_classificacao(
        conexao, conversa_id, "pix", "baixa", "neutro", False, "Dúvida sobre limite.", "demo"
    )
    # Cliente manda nova mensagem e a conversa é reclassificada.
    banco.salvar_classificacao(
        conexao, conversa_id, "fraude_seguranca", "urgente", "negativo", True, "Possível golpe.", "demo"
    )

    total = conexao.execute("SELECT COUNT(*) FROM classificacoes").fetchone()[0]
    classificacao = banco.buscar_classificacao(conexao, conversa_id)

    assert total == 1
    assert classificacao["categoria"] == "fraude_seguranca"
    assert classificacao["prioridade"] == "urgente"
    assert classificacao["precisa_humano"] is True


def test_conversa_sem_classificacao_retorna_none(conexao):
    conversa_id = banco.criar_conversa(conexao)

    assert banco.buscar_classificacao(conexao, conversa_id) is None
