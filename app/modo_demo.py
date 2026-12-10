"""Modo demonstração: respostas por palavras-chave, sem chamar a API.

Usado quando não há chave de API (ex.: link público) ou quando a API falha.
As respostas foram escritas à mão a partir do manual de atendimento.
"""

import re
import unicodedata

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
        "O Banco Ipê nunca pede esses dados, nem por chat, telefone ou WhatsApp. "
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
        "A conta do Banco Ipê é gratuita: sem mensalidade e sem tarifa para Pix, TED ou boleto. "
        "Você altera endereço, e-mail e telefone em **Perfil > Meus dados**, e pode pedir o "
        "encerramento em **Perfil > Encerrar conta** (com saldo zero e sem fatura em aberto).",
    ),
    (
        ["atendente", "humano", "pessoa", "horario", "reclama"],
        "Vou encaminhar você para um atendente humano. O horário é de segunda a sexta, das 8h "
        "às 20h, e sábado, das 9h às 15h. Casos de fraude são atendidos 24 horas.",
    ),
    (
        ["oi", "ola", "bom dia", "boa tarde", "boa noite"],
        "Olá! Sou o atendente virtual do Banco Ipê. Posso ajudar com Pix, cartão ou sua conta. "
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
