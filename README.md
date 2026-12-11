# Atendente virtual com IA para uma fintech

Atendente virtual do **Banco Lume**, uma fintech fictícia. Ele responde clientes sobre Pix, cartão e conta seguindo o manual de atendimento do banco, classifica cada conversa (assunto, prioridade, sentimento) e mostra as métricas do atendimento num painel feito com SQL.

**App publicado:** [atendente-fintech.streamlit.app](https://atendente-fintech-jtbcq5ft83nnfehrvkvb6a.streamlit.app) (roda em modo demonstração, sem custo; se estiver "dormindo", clique para acordar e espere uns segundos)

![Chat do Banco Lume: o cliente pergunta sobre o limite do Pix e relata um golpe; a barra lateral mostra a conversa classificada como fraude, prioridade urgente](docs/prints/chat.png)

## O problema

Centrais de atendimento recebem muitas perguntas repetidas ("qual o limite do Pix?", "como peço segunda via?") e, no meio delas, casos que não podem esperar, como um cliente que caiu num golpe. A equipe precisa de duas coisas: responder rápido o que é simples e saber na hora o que é urgente.

## O que o projeto faz

- **Responde no chat** com base só no manual do banco, com a resposta aparecendo aos poucos (streaming). Se a resposta não está no manual, encaminha para um atendente humano em vez de inventar.
- **Nunca pede dados sensíveis** (senha, CVV, número do cartão, código do token) e orienta o cliente que recebe esse pedido.
- **Classifica cada conversa** em categoria, prioridade, sentimento e "precisa de humano", com um resumo de uma frase. A IA devolve um JSON validado (saída estruturada), e golpe é sempre prioridade urgente.
- **Guarda tudo em SQLite**: conversas, mensagens e classificações.
- **Mostra um painel** com os assuntos que mais geram atendimento, a porcentagem de clientes insatisfeitos, a fila para atendimento humano e o volume por dia. Todos os números vêm de consultas SQL escritas à mão.
- **Funciona sem chave de API**, em modo demonstração: respostas e classificação por regras simples, sem custo.

![Painel de atendimento: frase de conclusão, quatro números principais e gráficos por categoria, prioridade, sentimento e dia](docs/prints/painel.png)

## Arquitetura

```mermaid
flowchart LR
    C["Chat do cliente<br/>Inicio.py"] --> A["atendente.py<br/>responde e classifica"]
    A -->|com chave| API["API do Claude"]
    A -->|sem chave ou com erro| D["modo_demo.py<br/>regras"]
    C --> B["banco.py<br/>grava e lê"]
    B --> DB[("SQLite<br/>atendimento.db")]
    DB --> Q["consultas.py<br/>SQL à mão"]
    Q --> P["Painel<br/>pages/1_Painel.py"]
```

O fluxo de uma mensagem: o cliente escreve no chat → a mensagem é salva no banco → o atendente responde (IA ou modo demonstração) → a resposta é salva → a conversa inteira é classificada de novo e a classificação é atualizada no banco → o painel lê tudo com SQL.

## Tecnologias

| Parte | Escolha |
|---|---|
| Linguagem | Python 3.12 |
| IA | API do Claude (SDK oficial `anthropic`), modelo configurável pela variável `MODELO_CLAUDE` |
| Saída estruturada | Pydantic (`messages.parse` com a classe `Classificacao`) |
| Banco | SQLite com o módulo `sqlite3`, SQL escrito à mão, sem ORM |
| Interface e painel | Streamlit, pandas e Altair (gráficos) |
| Testes | pytest (62 testes, nenhum chama a API real) |
| Integração contínua | GitHub Actions: os testes rodam em todo pull request |

## Como rodar localmente

Requer Python 3.11 ou mais recente (64 bits).

```bash
git clone https://github.com/pedrodow/atendente-fintech.git
cd atendente-fintech

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run Inicio.py
```

Na primeira vez, o app cria o banco `atendimento.db` e gera 60 conversas de exemplo para o painel não abrir vazio.

**Chave da API (opcional).** Sem chave, o app roda em **modo demonstração**. Para usar a IA, copie `.env.example` para `.env` e preencha `ANTHROPIC_API_KEY`. A chave nunca fica no código: localmente ela vem do `.env` e, no deploy, dos *Secrets* do Streamlit Cloud.

**Testes:**

```bash
pytest
```

## Exemplos de consultas SQL

Todas as consultas do painel ficam em [`app/consultas.py`](app/consultas.py), uma função por pergunta de negócio.

**Quais assuntos geram mais atendimento?**

```sql
SELECT categoria, COUNT(*) AS conversas
FROM classificacoes
GROUP BY categoria
ORDER BY conversas DESC, categoria
```

**Como os clientes se sentem?** A porcentagem usa `100.0`, e não `100`, porque no SQLite inteiro dividido por inteiro descarta as casas decimais.

```sql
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
```

O filtro por categoria da tabela de últimas conversas usa parâmetros (`WHERE (? IS NULL OR cl.categoria = ?)`), nunca SQL montado com f-string. Um teste confirma que um filtro malicioso como `' OR '1'='1` não devolve nenhuma linha.

## Decisões técnicas

- **SQLite sem ORM.** O volume é pequeno e o SQLite vem junto com o Python, sem servidor para instalar. Escrever o SQL à mão deixa cada consulta à vista. Eu trocaria por Postgres se o app tivesse vários usuários escrevendo ao mesmo tempo ou precisasse guardar os dados de forma permanente.
- **Manual inteiro no prompt, em vez de RAG.** O manual é curto (cerca de 1.500 tokens) e cabe inteiro no contexto. Buscar trechos com embeddings seria mais complexo e não traria ganho. O manual vai no prompt de sistema com **cache de prompt**, então as mensagens seguintes não pagam o preço cheio por ele.
- **Saída estruturada com Pydantic.** A classificação vira um objeto validado, não um texto para "garimpar". Os campos com valores fixos usam `Literal[...]`: a API só pode devolver uma das categorias previstas, e um valor fora da lista é recusado antes de chegar ao banco.
- **Modo demonstração.** Permite publicar o app sem gastar crédito nem expor chave. Ele também é a rede de segurança: se a API der erro (chave inválida, limite de uso, falha de conexão), aquela mensagem é respondida pelas regras, com um aviso na tela.
- **Recusas do modelo tratadas.** Se o modelo recusar um pedido, a API tenta automaticamente um modelo alternativo; se ainda assim houver recusa, o cliente recebe uma mensagem amigável e a classificação cai nas regras.
- **Custo sob controle.** As chamadas usam `effort` baixo (respostas curtas e baratas), o manual fica em cache e cada aba do navegador pode enviar no máximo 20 mensagens.
- **Segurança na interface.** A fala do cliente passa por `escape()` antes de entrar no HTML da página, para que um texto como `<img onerror=...>` nunca vire código.

## Limitações e próximos passos

Limitações conhecidas:

- Empresa, manual e conversas de exemplo são **fictícios**.
- O app publicado roda em **modo demonstração**, para não gerar custo. As respostas e a classificação com IA são cobertas por testes com a API simulada.
- No Streamlit Cloud o arquivo SQLite é **apagado quando o app reinicia**. Por isso o app gera os dados de exemplo de novo sempre que encontra o banco vazio.
- Não há login de usuários, e o manual cobre só Pix, cartão e conta.

Próximos passos:

- Medir a **acurácia do classificador** com um conjunto de perguntas de teste e a categoria esperada de cada uma.
- Botão para exportar as conversas em CSV.
- Integração com WhatsApp.
- Banco Postgres para guardar os dados de forma permanente.

## Autor

**Pedro**, formado em Sistemas de Informação e tecnólogo em Análise e Desenvolvimento de Sistemas.
GitHub: [pedrodow](https://github.com/pedrodow)

---

Empresa, manual e dados são fictícios, criados para fins de portfólio.
