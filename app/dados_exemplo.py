"""Gera conversas FICTÍCIAS para o painel não nascer vazio. Não chama a API.

Cada conversa de exemplo passa pelo mesmo caminho de uma conversa real:
as respostas vêm do modo demo, a classificação vem das regras do modo demo,
e tudo é gravado com as funções do banco.py (origem = 'exemplo').
"""

import random
import sqlite3
from datetime import datetime, timedelta

from app import banco, modo_demo

# Cada cenário é uma conversa: a lista das falas do cliente, em ordem.
# O peso diz quantas vezes ele aparece em relação aos outros (Pix é o mais comum).
CENARIOS = [
    (8, ["Qual o limite do Pix?"]),
    (5, ["Qual o limite do Pix à noite?", "Obrigado!"]),
    (4, ["Como agendo um Pix?"]),
    (5, ["Mandei um pix pra pessoa errada, e agora?"]),
    (3, ["Fiz um Pix por engano e a pessoa não devolve, que absurdo"]),
    (4, ["Caí num golpe no Pix, me ajuda"]),
    (3, ["Tem uma compra que eu não reconheço no meu cartão"]),
    (2, ["Acho que meu cartão foi clonado"]),
    (4, ["Perdi meu cartão, como peço segunda via?"]),
    (4, ["Quando fecha a minha fatura?"]),
    (3, ["Quero contestar uma compra da fatura"]),
    (3, ["Como bloqueio meu cartão?"]),
    (2, ["Como aumento o limite do cartão?"]),
    (3, ["Como abro uma conta?"]),
    (2, ["Quero encerrar minha conta"]),
    (3, ["A conta tem tarifa?", "Ótimo, valeu"]),
    (2, ["Como mudo meu telefone cadastrado?"]),
    (3, ["Vocês fazem empréstimo pessoal?"]),
    (2, ["Quero falar com um atendente humano"]),
    (2, ["Péssimo atendimento, não consigo fazer nada no app, quero fazer uma reclamação"]),
    (2, ["Vocês vendem seguro de carro?"]),
    (1, ["Me pediram minha senha por telefone, é do banco?"]),
    (2, ["Oi", "Qual o limite do Pix?"]),
]


def gerar(conexao: sqlite3.Connection, quantidade: int = 60, dias: int = 14,
          hoje: datetime | None = None, semente: int = 42) -> None:
    """Cria `quantidade` conversas de exemplo espalhadas pelos últimos `dias` dias.

    A semente fixa faz o "sorteio" sair sempre igual: os mesmos dados toda vez,
    o que deixa o painel e os testes previsíveis.
    """
    sorteio = random.Random(semente)
    hoje = (hoje or datetime.now()).replace(second=0, microsecond=0)
    pesos = [peso for peso, _ in CENARIOS]
    falas_por_cenario = [falas for _, falas in CENARIOS]

    for _ in range(quantidade):
        falas = sorteio.choices(falas_por_cenario, weights=pesos)[0]
        inicio = (hoje - timedelta(days=sorteio.randint(0, dias - 1))).replace(
            hour=sorteio.randint(8, 21), minute=sorteio.randint(0, 59), second=0, microsecond=0
        )
        inicio = min(inicio, hoje)  # uma conversa de hoje não pode estar no futuro
        conversa_id = banco.criar_conversa(conexao, origem="exemplo", iniciada_em=inicio.isoformat())

        historico = []
        momento = inicio
        for fala in falas:
            resposta = modo_demo.responder(fala)
            for autor, texto in (("cliente", fala), ("atendente", resposta)):
                banco.salvar_mensagem(conexao, conversa_id, autor, texto, criada_em=momento.isoformat())
                historico.append({"autor": autor, "texto": texto})
                momento += timedelta(minutes=1)

        classificacao = modo_demo.classificar(historico)
        banco.salvar_classificacao(
            conexao, conversa_id, **classificacao.model_dump(), modo="demo", atualizada_em=momento.isoformat()
        )


def popular_se_vazio(conexao: sqlite3.Connection) -> bool:
    """Gera os dados de exemplo só se o banco não tiver nenhuma conversa.

    No Streamlit Cloud o arquivo .db é apagado quando o app reinicia; assim o
    painel publicado nunca aparece vazio. Devolve True se gerou.
    """
    total = conexao.execute("SELECT COUNT(*) FROM conversas").fetchone()[0]
    if total > 0:
        return False
    gerar(conexao)
    return True
