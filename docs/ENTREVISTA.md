# Perguntas de entrevista sobre o projeto

Respostas curtas, do jeito que eu explicaria numa entrevista. Cada uma aponta o arquivo onde dá para mostrar o código.

## 1. Me explica o fluxo de uma mensagem no seu sistema.

O cliente escreve no chat ([`Inicio.py`](../Inicio.py)). Primeiro eu salvo a mensagem no SQLite. Depois o atendente responde: com chave de API, a resposta vem do Claude em streaming, aparecendo aos poucos; sem chave, vem do modo demonstração, por palavras-chave. A resposta também é salva. Em seguida a conversa inteira é classificada de novo (categoria, prioridade, sentimento, se precisa de humano e um resumo) e a classificação é atualizada no banco com um upsert. O painel só lê o banco, com as consultas SQL de [`app/consultas.py`](../app/consultas.py).

## 2. Como você garante que a IA não inventa informação?

Três coisas. O manual do banco vai inteiro no prompt de sistema, e as instruções dizem para responder **só** com o que está nele. Quando a resposta não está no manual, a instrução é dizer isso e encaminhar para um atendente humano, nunca chutar um prazo ou uma taxa. E as regras de segurança estão escritas de forma explícita: o atendente nunca pede senha, CVV, número do cartão ou código do token. Não existe garantia de 100% com um modelo de linguagem, por isso o próximo passo seria uma avaliação com perguntas de teste, incluindo perguntas "pegadinha".

## 3. Por que SQLite e não MySQL ou Postgres? Quando você trocaria?

Porque o volume é pequeno e o SQLite vem com o Python: não tem servidor para instalar nem configurar, o banco é um arquivo. Para um projeto de demonstração, é a escolha mais simples que resolve. Eu trocaria por Postgres quando tivesse muitos usuários escrevendo ao mesmo tempo, quando precisasse guardar os dados para sempre (no Streamlit Cloud o arquivo do SQLite é apagado quando o app reinicia) ou quando precisasse de controle de acesso por usuário. Como escrevi o SQL à mão e com parâmetros `?`, a migração seria quase só trocar a conexão.

## 4. Mostra uma consulta SQL do painel e explica.

Esta responde "como os clientes se sentem?":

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

O `GROUP BY` junta as conversas de cada sentimento e o `COUNT(*)` conta cada grupo. A subconsulta conta o total, para calcular a porcentagem. Uso `100.0` e não `100` porque no SQLite inteiro dividido por inteiro corta as casas decimais. E o `ORDER BY CASE` põe os sentimentos numa ordem lógica, em vez da alfabética.

## 5. O que é saída estruturada e por que você usou?

É pedir para a IA responder num formato fixo, um JSON que segue um esquema, em vez de texto livre. Eu defini a classe `Classificacao` com Pydantic ([`app/modelos.py`](../app/modelos.py)). O SDK transforma essa classe num JSON Schema e a API é obrigada a responder nesse formato. Os campos com valores fixos usam `Literal[...]`: a categoria só pode ser pix, cartão, conta, empréstimo, fraude ou outros. Sem isso, a IA poderia escrever "Pix", "PIX" ou "transferência" para o mesmo assunto, e o gráfico do painel mostraria três barras para uma coisa só.

## 6. Quanto custa rodar isso? Como reduziria o custo?

O app publicado roda em modo demonstração, então hoje o custo é zero. Com a IA ligada, cada mensagem do cliente gera duas chamadas: a resposta e a classificação. Pela tabela de preços do modelo que configurei (US$ 4 por milhão de tokens de entrada e US$ 20 por milhão de saída), estimo algo em torno de 1 a 2 centavos de dólar por mensagem. É uma conta minha, não medi em produção.

Para reduzir, já usei três coisas:

- **Cache de prompt no manual:** a leitura do cache custa uma fração do preço normal.
- **`effort` baixo:** respostas mais curtas e diretas.
- **Limite de 20 mensagens por aba:** evita que alguém gaste meus créditos.

O próximo passo seria trocar por um modelo menor, como o Haiku, pela variável `MODELO_CLAUDE`. Nesse caso eu teria que tirar o fallback automático de recusa, que esse modelo não tem.

## 7. Como você testou sem gastar com a API?

Os 62 testes rodam com pytest e nenhum chama a API de verdade. Para as funções do banco, das consultas e do modo demonstração, não precisa de API. Para a tela do chat, uso o `AppTest` do Streamlit, que roda a página sem navegador. Nos testes que simulam a IA, eu troco as funções que chamam a API por funções falsas, com o `monkeypatch` do pytest. Também criei uma proteção automática: se algum teste chamar a API real sem querer, ele falha. Ela pegou dois testes que fariam isso. O GitHub Actions roda tudo em cada pull request, e a branch principal só aceita código com os testes passando.

## 8. O que faria diferente com mais tempo?

Mediria a acurácia do classificador: umas 15 perguntas com a categoria esperada e um script que calcula a porcentagem de acerto. Hoje eu sei que funciona nos casos que testei, mas não tenho um número. Também colocaria Postgres para os dados não sumirem, login para separar atendentes e clientes, e testaria a IA com a chave ligada por um período para medir o custo real em vez de estimar.

## 9. Como trataria dados sensíveis de clientes (LGPD)?

Hoje o app já não pede dados sensíveis e orienta o cliente a não passar senha nem código. Mas ele grava o texto das mensagens do jeito que o cliente digitou. Num banco de verdade, eu:

- **Mascararia antes de gravar:** CPF, número de cartão e telefone.
- **Definiria um prazo para guardar as conversas** e apagaria depois.
- **Limitaria quem pode ver o painel:** login e permissão.
- **Deixaria claro para o cliente que a conversa é registrada e para quê.**
- **Mandaria para a API só o necessário,** sob um contrato de tratamento de dados com o fornecedor.

## 10. Qual parte foi mais difícil e o que você aprendeu?

Testar a tela do chat sem chamar a API. O Streamlit roda o script inteiro de novo a cada interação, e eu precisava ter certeza de que nenhum teste gastava crédito sem eu perceber. A solução foi trocar as funções da API por versões falsas e criar uma proteção que reprova qualquer teste que chame a API real. Aprendi que um teste só vale se eu confiar que ele está testando o que eu acho que está.

Outra parte difícil foi fazer o modo demonstração classificar bem só com palavras-chave. A palavra "med", por exemplo, dava falso positivo em Pix. Aprendi a olhar os dados gerados, e não só os testes que passaram.
