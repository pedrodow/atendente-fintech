"""Identidade visual do app: CSS, cabeçalho, ficha de classificação e nomes de exibição.

As cores-base estão no tema (.streamlit/config.toml); aqui ficam os pedaços de
HTML que o Streamlit não oferece prontos, e o CSS que os estiliza (estilo.css).
"""

from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st

ARQUIVO_CSS = Path(__file__).with_name("estilo.css")

# As mesmas cores do tema, para os gráficos (o Altair não lê o config.toml).
ROSA = "#E6007A"  # ipê-rosa neon: o que merece atenção
# Barras fora de destaque: roxo apagado (2,9:1 sobre o fundo). Fica legível
# porque cada barra também tem o número escrito na ponta.
NEUTRO = "#5A5390"
TINTA = "#EEECF8"  # cor do texto (os números na ponta das barras)

# Nomes amigáveis só para exibir; no banco continuam os valores curtos.
NOMES_CATEGORIA = {
    "pix": "Pix",
    "cartao": "Cartão",
    "conta": "Conta",
    "emprestimo": "Empréstimo",
    "fraude_seguranca": "Fraude e segurança",
    "outros": "Outros",
}
NOMES_PRIORIDADE = {"baixa": "Baixa", "media": "Média", "alta": "Alta", "urgente": "Urgente"}
NOMES_SENTIMENTO = {"positivo": "Positivo", "neutro": "Neutro", "negativo": "Negativo"}

# Logotipo: uma flor de ipê de 5 pétalas (magenta) com o miolo lima.
# Cada pétala é a mesma elipse, girada de 72 em 72 graus (360 / 5).
LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'
    '<g fill="#E6007A">'
    '<ellipse cx="20" cy="10.5" rx="6" ry="9.5"/>'
    '<ellipse cx="20" cy="10.5" rx="6" ry="9.5" transform="rotate(72 20 20)"/>'
    '<ellipse cx="20" cy="10.5" rx="6" ry="9.5" transform="rotate(144 20 20)"/>'
    '<ellipse cx="20" cy="10.5" rx="6" ry="9.5" transform="rotate(216 20 20)"/>'
    '<ellipse cx="20" cy="10.5" rx="6" ry="9.5" transform="rotate(288 20 20)"/>'
    "</g>"
    '<circle cx="20" cy="20" r="5.5" fill="#D4FF3F" stroke="#0A0918" stroke-width="1.5"/>'
    "</svg>"
)
# O st.html filtra <svg> por segurança, então o desenho vai como imagem:
# um "data URI" carrega o arquivo dentro do próprio endereço, em base64.
LOGO = (
    '<img class="marca-logo" alt="" '
    f'src="data:image/svg+xml;base64,{b64encode(LOGO_SVG.encode()).decode()}">'
)


def aplicar_estilo() -> None:
    """Carrega o estilo.css na página (o Streamlit coloca o arquivo dentro de <style>)."""
    st.html(ARQUIVO_CSS)


def cabecalho(titulo: str, subtitulo: str, selo: str | None = None) -> None:
    """Topo da página: marca do banco, um selo opcional, título e subtítulo."""
    # escape() troca < > & " por códigos seguros. Aqui os textos são nossos,
    # mas o hábito evita que um texto vire HTML sem querer.
    selo_html = f'<span class="selo"><span class="selo-ponto"></span>{escape(selo)}</span>' if selo else ""
    st.html(
        f'<header class="cabecalho">'
        f'<div class="marca">{LOGO}<span class="marca-nome">Banco Ipê</span>{selo_html}</div>'
        f'<h1 class="titulo">{escape(titulo)}</h1>'
        f'<p class="subtitulo">{escape(subtitulo)}</p>'
        f"</header>"
    )


def ficha_classificacao(classificacao: dict) -> str:
    """HTML do cartão "Classificação desta conversa", mostrado na barra lateral."""
    prioridade = classificacao["prioridade"]
    if classificacao["precisa_humano"]:
        humano = '<p class="ficha-humano ficha-humano-sim">Encaminhar para um atendente humano</p>'
    else:
        humano = '<p class="ficha-humano">Resolvido pelo atendente virtual</p>'
    quem = "IA" if classificacao["modo"] == "ia" else "regras (modo demonstração)"

    # O resumo contém a fala do cliente: escape() é OBRIGATÓRIO aqui. Sem ele,
    # um cliente que digitasse "<img src=x onerror=...>" injetaria HTML na página.
    return (
        f'<div class="ficha">'
        f'<p class="ficha-titulo">Classificação desta conversa</p>'
        f'<div class="ficha-linha"><span>Categoria</span>'
        f"<strong>{escape(NOMES_CATEGORIA[classificacao['categoria']])}</strong></div>"
        f'<div class="ficha-linha"><span>Prioridade</span>'
        f'<span class="chip chip-{prioridade}">{escape(NOMES_PRIORIDADE[prioridade])}</span></div>'
        f'<div class="ficha-linha"><span>Sentimento</span>'
        f"<strong>{escape(NOMES_SENTIMENTO[classificacao['sentimento']])}</strong></div>"
        f"{humano}"
        f'<p class="ficha-resumo">{escape(classificacao["resumo"])}</p>'
        f'<p class="ficha-rodape">Classificado por {quem}</p>'
        f"</div>"
    )
