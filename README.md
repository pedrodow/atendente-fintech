# Atendente virtual de fintech com IA

Atendente virtual do **Banco Lume** (fintech fictícia) que responde clientes sobre Pix, cartão e conta com base num manual de atendimento, classifica cada conversa com a API do Claude, salva tudo em SQLite e mostra métricas num painel feito com SQL.

> 🚧 **Em construção.** Este README será completado ao fim do projeto.

## Como rodar localmente

Requer Python 3.11 ou mais recente (64 bits).

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run Inicio.py
```

**Chave da API (opcional):** copie `.env.example` para `.env` e preencha `ANTHROPIC_API_KEY`. Sem chave, o app roda em **Modo demonstração**, com respostas simples por palavras-chave.

## Testes

```bash
pytest
```

Os testes nunca chamam a API real.

---

Empresa, manual e dados são fictícios, criados para fins de portfólio.
