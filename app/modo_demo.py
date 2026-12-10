"""Modo demonstração: respostas e classificação por palavras-chave, sem chamar a API.

Usado quando não há chave de API (ex.: link público) ou quando a API falha.
As respostas foram escritas à mão a partir do manual de atendimento.
"""

import re
import unicodedata

from app.modelos import Classificacao

# Regras na ORDEM em que são testadas: a primeira que casar responde.
# Por isso fraude vem primeiro: "caí num golpe no Pix" tem que ser tratado
# como golpe (urgente), e não como dúvida comum de Pix.
# Cada regra: (palavras-chave sem acento, resposta).
REGRAS = [
    (
        ["golpe", "fraude", "clonad", "roubad", "furtad", "nao reconhec", "suspeit", "invadid"],
        "Sinto muito por isso. Primeiro, bloqueie seu cartão agora pelo app, em "
        "**Cartões > Bloquear cartão**. Não clique em links nem passe códigos para ninguém. "
        "Vou encaminhar você para um atendente humano com prioridade urgente: casos de "
        "fraude são atendidos 24 horas por dia.",
    ),
    (
        ["senha", "cvv", "token", "codigo de seguranca"],
        "Por segurança, nunca envie senha, CVV, número completo do cartão ou código do token. "
        "O Banco Lume nunca pede esses dados, nem por chat, telefone ou WhatsApp. "
        "Posso ajudar em mais alguma coisa?",
    ),
    (
        ["engano", "errad", "devolu"],
        "Se você fez um Pix por engano, o primeiro passo é pedir a devolução a quem recebeu. "
        "Se a pessoa não devolver, abra uma contestação pelo MED em até **80 dias**, no app em "
        "**Pix > Meus Pix > Contestar**. A análise leva até 7 dias úteis.",
    ),
    (
        ["agend"],
        "Você pode agendar um Pix com até **60 dias** de antecedência, em **Pix > Agendar**. "
        "Dá para cancelar até as 23h59 do dia anterior à data marcada.",
    ),
    (
        ["pix"],
        "O limite do Pix é de **R$ 5.000,00** por transação de dia (6h às 20h) e "
        "**R$ 1.000,00** à noite (20h às 6h). Você ajusta em **Pix > Meus limites**: "
        "a redução vale na hora e o aumento leva 24 horas. Posso ajudar em mais alguma coisa?",
    ),
    (
        ["segunda via", "perdi", "perdido"],
        "Primeiro faça o bloqueio definitivo em **Cartões > Bloquear cartão**. Depois peça a "
        "segunda via em **Cartões > Pedir segunda via**. A primeira do ano é gratuita; a partir "
        "da segunda custa R$ 15,00. A entrega leva até 10 dias úteis.",
    ),
    (
        ["fatura", "vencimento", "contest", "compra"],
        "A fatura fecha 7 dias antes do vencimento, que pode ser dia 5, 10, 15, 20 ou 25. "
        "Para contestar uma compra, use **Cartões > Fatura > Contestar compra** em até 90 dias "
        "após a compra. A análise leva até 30 dias.",
    ),
    (
        ["bloque"],
        "Você bloqueia o cartão pelo app em **Cartões > Bloquear cartão**. O bloqueio temporário "
        "pode ser desfeito a qualquer momento; em perda ou roubo, use o definitivo.",
    ),
    (
        ["cartao", "limite"],
        "O limite do cartão aparece em **Cartões > Limite**. Você pode reduzir quando quiser; "
        "pedidos de aumento são analisados em até 5 dias úteis.",
    ),
    (
        ["emprest", "financiamento", "credito pessoal"],
        "Sobre empréstimo, quem ajuda é nossa equipe humana. Vou encaminhar você para um "
        "atendente, de segunda a sexta das 8h às 20h e sábado das 9h às 15h.",
    ),
    (
        ["abrir", "abertura", "encerr", "tarifa", "taxa", "gratuit", "endereco", "telefone", "email", "conta"],
        "A conta do Banco Lume é gratuita: sem mensalidade e sem tarifa para Pix, TED ou boleto. "
        "Você altera endereço, e-mail e telefone em **Perfil > Meus dados**, e pode pedir o "
        "encerramento em **Perfil > Encerrar conta** (com saldo zero e sem fatura em aberto).",
    ),
    (
        ["atendente", "humano", "pessoa", "horario", "reclama"],
        "Vou encaminhar você para um atendente humano. O horário é de segunda a sexta, das 8h "
        "às 20h, e sábado, das 9h às 15h. Casos de fraude são atendidos 24 horas.",
    ),
    (
        ["obrigad", "valeu", "resolveu"],
        "Por nada! Fico feliz em ajudar. Se precisar de algo mais sobre Pix, cartão ou conta, é só chamar.",
    ),
    (
        ["oi", "ola", "bom dia", "boa tarde", "boa noite"],
        "Olá! Sou o atendente virtual do Banco Lume. Posso ajudar com Pix, cartão ou sua conta. "
        "O que você precisa?",
    ),
]

RESPOSTA_PADRAO = (
    "Não encontrei essa informação no meu manual. Para não passar nada errado, vou "
    "encaminhar você para um atendente humano, de segunda a sexta das 8h às 20h e "
    "sábado das 9h às 15h."
)


def normalizar(texto: str) -> str:
    """Deixa o texto em minúsculas, sem acentos e sem pontuação.

    Assim "Cartão!" e "cartao" viram a mesma coisa e casam com a mesma regra.
    """
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    so_letras = re.sub(r"[^a-z0-9 ]", " ", sem_acento.lower())
    return " ".join(so_letras.split())


def contem_palavra(texto_normalizado: str, palavra: str) -> bool:
    """True se alguma palavra do texto COMEÇA com a palavra-chave.

    O espaço na frente evita falsos positivos no meio de palavras: "pix" casa
    com "pix" e "pixs", mas "med" não casaria com "remedio".
    """
    return f" {palavra}" in f" {texto_normalizado}"


def responder(pergunta: str) -> str:
    """Resposta do modo demonstração para uma pergunta do cliente."""
    texto = normalizar(pergunta)
    for palavras_chave, resposta in REGRAS:
        if any(contem_palavra(texto, palavra) for palavra in palavras_chave):
            return resposta
    return RESPOSTA_PADRAO


# ---------------------------------------------------------------------------
# Classificação por regras (mesmo formato da classificação feita pela IA)
# ---------------------------------------------------------------------------

# Ordem importa: a primeira categoria que casar vence, e fraude vem primeiro.
CATEGORIAS = [
    ("fraude_seguranca", ["golpe", "fraude", "clonad", "roubad", "furtad", "nao reconhec", "suspeit", "invadid",
                          "pediram", "cvv"]),
    ("emprestimo", ["emprest", "financiamento", "credito pessoal"]),
    ("pix", ["pix"]),
    ("cartao", ["cartao", "fatura", "vencimento", "segunda via", "bloque", "contest", "compra"]),
    ("conta", ["conta", "abrir", "abertura", "encerr", "tarifa", "taxa", "endereco", "telefone", "email"]),
]

NOMES_CATEGORIA = {
    "fraude_seguranca": "Suspeita de golpe ou fraude",
    "emprestimo": "Dúvida sobre empréstimo",
    "pix": "Dúvida sobre Pix",
    "cartao": "Dúvida sobre cartão",
    "conta": "Dúvida sobre a conta",
    "outros": "Assunto geral",
}

PALAVRAS_NEGATIVAS = ["absurdo", "pessim", "horrivel", "raiva", "irritad", "ridicul", "cansad",
                      "nao consigo", "problema", "demora", "reclama", "golpe", "roubad"]
PALAVRAS_POSITIVAS = ["obrigad", "otimo", "excelente", "perfeito", "valeu", "resolveu", "gostei"]
PALAVRAS_ACAO = ["engano", "errad", "devolu", "contest", "segunda via", "perdi", "bloque"]
PALAVRAS_PEDE_HUMANO = ["atendente", "humano", "pessoa", "reclama"]


def contem_alguma(texto_normalizado: str, palavras: list[str]) -> bool:
    return any(contem_palavra(texto_normalizado, palavra) for palavra in palavras)


def classificar(historico: list[dict]) -> Classificacao:
    """Classifica a conversa por regras simples, olhando só as falas do cliente."""
    falas_cliente = [m["texto"] for m in historico if m["autor"] == "cliente"]
    texto = normalizar(" ".join(falas_cliente))

    categoria = "outros"
    palavras_da_categoria = []
    for nome, palavras in CATEGORIAS:
        if contem_alguma(texto, palavras):
            categoria = nome
            palavras_da_categoria = palavras
            break

    # Negativo vence positivo: "obrigado, mas isso é um absurdo" é negativo.
    if contem_alguma(texto, PALAVRAS_NEGATIVAS):
        sentimento = "negativo"
    elif contem_alguma(texto, PALAVRAS_POSITIVAS):
        sentimento = "positivo"
    else:
        sentimento = "neutro"

    if categoria == "fraude_seguranca":
        prioridade = "urgente"  # regra do manual: golpe é sempre urgente
    elif sentimento == "negativo":
        prioridade = "alta"
    elif contem_alguma(texto, PALAVRAS_ACAO):
        prioridade = "media"
    else:
        prioridade = "baixa"

    # O atendente demo respondeu "não encontrei no manual"? Então vai para humano.
    fora_do_manual = any(m["texto"] == RESPOSTA_PADRAO for m in historico if m["autor"] == "atendente")
    precisa_humano = (
        categoria in ("fraude_seguranca", "emprestimo")
        or contem_alguma(texto, PALAVRAS_PEDE_HUMANO)
        or fora_do_manual
    )

    # O resumo cita a fala que definiu a categoria (ex.: a que fala de golpe),
    # e não a primeira, que pode ser sobre outro assunto.
    falas_do_assunto = [f for f in falas_cliente if contem_alguma(normalizar(f), palavras_da_categoria)]
    fala_citada = (falas_do_assunto or falas_cliente or [""])[0]
    resumo = f"{NOMES_CATEGORIA[categoria]}: \"{fala_citada[:80]}\""

    return Classificacao(
        categoria=categoria,
        prioridade=prioridade,
        sentimento=sentimento,
        precisa_humano=precisa_humano,
        resumo=resumo,
    )
