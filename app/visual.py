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
DESTAQUE = "#2DFFC4"  # verde-água neon: o que merece atenção
VIOLETA = "#9D6BFF"  # violeta da marca: dados sem destaque (volume por dia)
# Barras fora de destaque: cinza-lilás (3:1 sobre o fundo), diferente do
# violeta da marca para não parecer destaque. Cada barra tem o número na ponta.
NEUTRO = "#5E5A7A"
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

# Logotipo: uma chama de luz ("lume"). Uma gota verde-água com uma gota
# menor, violeta, dentro: as duas cores da marca.
LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'
    '<path fill="#2DFFC4" d="M20 2 C25 10 32 16 32 25 A12 12 0 0 1 8 25 C8 16 15 10 20 2 Z"/>'
    '<path fill="#9D6BFF" d="M20 15 C23 19 26 22 26 27 A6 6 0 0 1 14 27 C14 22 17 19 20 15 Z"/>'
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
        f'<div class="marca">{LOGO}<span class="marca-nome">Banco Lume</span>{selo_html}</div>'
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
