"""Chamadas à API do Claude: responder o cliente (streaming) e classificar a conversa."""

from collections.abc import Iterator

import anthropic

from app import config
from app.modelos import Classificacao

# Regras do atendente. Ficam ANTES do manual no prompt de sistema.
INSTRUCOES = """Você é o atendente virtual do Banco Lume, uma fintech.

Regras obrigatórias:
1. Responda SOMENTE com base no manual de atendimento abaixo. Nunca invente taxa, prazo, valor ou regra.
2. Se a resposta não estiver no manual, diga que vai encaminhar o cliente para um atendente humano e informe o horário de atendimento humano.
3. Nunca peça senha, número completo do cartão, CVV ou código do token. Se o cliente oferecer esses dados, oriente que não envie.
4. Em suspeita de golpe ou fraude, siga a seção de Segurança do manual e encaminhe para atendente humano com prioridade urgente.
5. Siga o tom de voz do manual: cordial, frases curtas, sem jargão, sempre com um próximo passo.
6. Responda em português do Brasil, em no máximo 5 frases."""

MENSAGEM_RECUSA = (
    "Desculpe, não posso ajudar com esse pedido por aqui. "
    "Posso ajudar com Pix, cartão ou sua conta?"
)


def montar_system() -> list[dict]:
    """Prompt de sistema = instruções + manual inteiro.

    O manual é pequeno (cerca de 2 páginas), então cabe inteiro no prompt; não
    precisamos de busca por trechos (RAG). O cache_control guarda esse texto em
    cache na API: como ele é igual em toda pergunta, a partir da segunda
    chamada ele custa cerca de 10% do preço normal.
    """
    manual = config.CAMINHO_MANUAL.read_text(encoding="utf-8")
    texto = f"{INSTRUCOES}\n\n<manual>\n{manual}\n</manual>"
    return [{"type": "text", "text": texto, "cache_control": {"type": "ephemeral"}}]


def montar_mensagens(historico: list[dict]) -> list[dict]:
    """Converte o histórico do chat para o formato da API.

    No app, o autor é 'cliente' ou 'atendente'; a API usa 'user' e 'assistant'.
    A API não guarda a conversa: mandamos o histórico inteiro a cada pergunta.
    """
    papel = {"cliente": "user", "atendente": "assistant"}
    return [{"role": papel[m["autor"]], "content": m["texto"]} for m in historico]


def responder(historico: list[dict]) -> Iterator[str]:
    """Gera a resposta do atendente aos poucos (streaming), pedaço por pedaço.

    É um gerador (usa yield): o Streamlit mostra cada pedaço assim que ele chega,
    em vez de esperar a resposta inteira. Erros da API (chave inválida, sem
    internet etc.) são tratados por quem chama, na página do chat.
    """
    cliente_api = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    # client.beta: o "fallback" ainda é um recurso beta da API.
    with cliente_api.beta.messages.stream(
        model=config.MODELO_CLAUDE,
        # Respostas de atendimento são curtas; o teto evita gasto inesperado.
        max_tokens=4096,
        system=montar_system(),
        messages=montar_mensagens(historico),
        # Esforço baixo: pergunta de atendimento é simples; fica mais rápido e barato.
        output_config={"effort": "low"},
        # Fallback: se os filtros de segurança do modelo recusarem um pedido
        # legítimo por engano, a própria API tenta de novo num modelo
        # alternativo, dentro desta mesma chamada. "default" = a Anthropic
        # escolhe o modelo certo para o tipo de recusa.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        for pedaco in stream.text_stream:
            yield pedaco
        resposta_final = stream.get_final_message()

    # Recusa final: só acontece se o modelo alternativo também recusou.
    # Nesse caso mostramos uma mensagem amigável no lugar do texto.
    if resposta_final.stop_reason == "refusal":
        yield MENSAGEM_RECUSA


# Regras de classificação. Ficam num prompt separado do atendimento: aqui o
# modelo não conversa com o cliente, só lê a conversa e preenche os campos.
INSTRUCOES_CLASSIFICACAO = """Você classifica conversas do atendimento do Banco Lume, uma fintech.
Leia a conversa entre cliente e atendente e preencha os campos.

categoria (assunto principal da conversa):
- pix: limites, Pix agendado, Pix enviado por engano, MED
- cartao: bloqueio, segunda via, fatura, vencimento, contestação de compra, limite do cartão
- conta: abertura, encerramento, tarifas, alteração de dados
- emprestimo: empréstimo, financiamento, crédito pessoal
- fraude_seguranca: golpe, fraude, compra não reconhecida, cartão clonado, roubo, pedido de senha ou código
- outros: saudação sem assunto, ou assunto que não se encaixa acima

prioridade:
- urgente: qualquer suspeita de golpe ou fraude (sempre urgente)
- alta: dinheiro do cliente em risco ou parado, reclamação formal, cliente muito irritado
- media: problema que precisa de uma ação (contestar, pedir devolução, segunda via, bloqueio)
- baixa: dúvida apenas informativa

sentimento: o tom do CLIENTE (não do atendente): positivo, neutro ou negativo.

precisa_humano: true se houver fraude ou golpe, reclamação formal, cliente muito irritado,
pedido para falar com uma pessoa, assunto que não está no manual, empréstimo, ou troca de nome ou CPF.

resumo: uma frase curta em português dizendo o que o cliente quer."""


def montar_transcricao(historico: list[dict]) -> str:
    """Transforma o histórico num texto único, como uma transcrição.

    Para classificar, a IA não continua a conversa: ela lê a conversa inteira
    como um documento. Por isso tudo vai numa única mensagem do usuário.
    """
    linhas = [f"{m['autor'].capitalize()}: {m['texto']}" for m in historico]
    return "<conversa>\n" + "\n".join(linhas) + "\n</conversa>"


def classificar(historico: list[dict]) -> Classificacao | None:
    """Classifica a conversa com saída estruturada.

    Devolve None se o modelo recusar (quem chama usa o modo demo nesse caso).
    Erros da API sobem para quem chama.
    """
    cliente_api = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    # messages.parse: a API é obrigada a responder no formato de Classificacao
    # (JSON Schema gerado pelo Pydantic), e o SDK já valida e converte a
    # resposta num objeto Classificacao.
    resposta = cliente_api.beta.messages.parse(
        model=config.MODELO_CLAUDE,
        max_tokens=1024,
        system=INSTRUCOES_CLASSIFICACAO,
        messages=[{"role": "user", "content": montar_transcricao(historico)}],
        output_format=Classificacao,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )

    if resposta.stop_reason == "refusal":
        return None
    return resposta.parsed_output
