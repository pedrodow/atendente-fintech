"""Cria ~60 conversas FICTÍCIAS no atendimento.db, sem chamar a API.

Uso (na raiz do projeto):
    python scripts/gerar_dados_exemplo.py

O app também faz isso sozinho quando o banco está vazio; este script serve
para gerar os dados na mão (por exemplo, depois de apagar o .db).
"""

import sys
from pathlib import Path

# Permite rodar "python scripts/..." da raiz: coloca a raiz no caminho do Python
# para o "from app import ..." funcionar.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import banco, consultas, dados_exemplo  # noqa: E402  (import depois do sys.path)

if __name__ == "__main__":
    conexao = banco.conectar()
    banco.criar_tabelas(conexao)
    dados_exemplo.gerar(conexao)
    total = consultas.totais(conexao)
    print(f"Pronto: {total['conversas']} conversas e {total['mensagens']} mensagens no banco.")
    conexao.close()
