"""Configurações do app: chave da API, modelo e limites.

Tudo que muda entre "meu computador" e "deploy" fica aqui, num lugar só.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Pasta raiz do projeto (um nível acima de app/). Usar caminho absoluto evita
# erro de "arquivo não encontrado" quando o app é rodado de outra pasta.
PASTA_PROJETO = Path(__file__).resolve().parent.parent

# Lê o arquivo .env (se existir) e coloca os valores em os.environ.
# No deploy não existe .env; lá a chave vem do st.secrets (ver abaixo).
load_dotenv(PASTA_PROJETO / ".env")


def _ler_configuracao(nome: str, padrao: str = "") -> str:
    """Procura um valor primeiro nas variáveis de ambiente e depois no st.secrets."""
    valor = os.environ.get(nome, "").strip()
    if valor:
        return valor

    # st.secrets é como o Streamlit Cloud entrega segredos ao app.
    # Localmente o arquivo de secrets pode não existir e o Streamlit lança erro,
    # por isso o try/except: sem secrets, seguimos com o valor padrão.
    try:
        import streamlit as st

        return str(st.secrets.get(nome, padrao)).strip()
    except Exception:
        return padrao


ANTHROPIC_API_KEY = _ler_configuracao("ANTHROPIC_API_KEY")
MODELO_CLAUDE = _ler_configuracao("MODELO_CLAUDE", "claude-opus-5-5")

# Sem chave, o app funciona em "Modo demonstração" (respostas por palavras-chave).
MODO_DEMO = ANTHROPIC_API_KEY == ""

# Limite de segurança: evita que alguém gaste meus créditos no app publicado.
MAX_MENSAGENS_POR_SESSAO = 20

# Se o banco estiver vazio ao abrir o app, gera conversas fictícias de exemplo.
# Os testes desligam isto para começar sempre com o banco vazio.
GERAR_DADOS_EXEMPLO = True

CAMINHO_BANCO = PASTA_PROJETO / "atendimento.db"
CAMINHO_MANUAL = PASTA_PROJETO / "dados" / "manual_atendimento.md"
