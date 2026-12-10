"""Painel de métricas do atendimento.

Todos os números vêm das consultas SQL de app/consultas.py. Esta página só
decide COMO mostrar (gráfico, número ou tabela).
"""

import altair as alt
import pandas as pd
import streamlit as st

from app import banco, config, consultas, dados_exemplo

# Uma cor só: cada gráfico tem uma única série, e as barras já têm nome.
# Usar uma cor por barra repetiria a informação e confundiria quem não vê cores.
COR = "#257de0"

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


def grafico_de_barras(titulo: str, dados: pd.DataFrame, coluna: str) -> None:
    """Barras deitadas + a mesma tabela num "Ver dados" (para quem prefere ler os números).

    Deitadas porque os nomes ("Fraude e segurança") ficam legíveis na horizontal,
    em vez de aparecerem girados embaixo de cada barra.
    """
    st.subheader(titulo)
    st.bar_chart(
        dados,
        x=coluna,
        y="conversas",
        color=COR,
        horizontal=True,
        sort=False,  # mantém a ordem que veio do ORDER BY do SQL
        # x_label e y_label seguem as COLUNAS (x = nomes, y = contagem),
        # mesmo com as barras deitadas.
        x_label="",
        y_label="Conversas",
    )
    with st.expander("Ver dados"):
        st.dataframe(dados, hide_index=True)


st.set_page_config(page_title="Banco Ipê - Painel", page_icon="📊", layout="wide")

conexao = banco.conectar()
banco.criar_tabelas(conexao)
if config.GERAR_DADOS_EXEMPLO:
    dados_exemplo.popular_se_vazio(conexao)

st.title("Painel de atendimento")

total = consultas.totais(conexao)
if total["conversas"] == 0:
    st.info("Ainda não há conversas. Converse no chat para ver as métricas aqui.")
    conexao.close()
    st.stop()

if total["conversas_exemplo"] > 0:
    st.caption(
        f"{total['conversas_exemplo']} das {total['conversas']} conversas são dados de exemplo "
        "fictícios, criados para demonstração."
    )

# --- Números principais ---------------------------------------------------
fila = consultas.fila_atendimento_humano(conexao)
negativo = consultas.percentual_negativo(conexao)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Conversas", total["conversas"], border=True)
col2.metric("Mensagens", total["mensagens"], border=True)
col3.metric(
    "Clientes insatisfeitos",
    f"{negativo:.1f}%".replace(".", ","),
    help="Porcentagem das conversas com sentimento negativo.",
    border=True,
)
col4.metric(
    "Na fila para humano",
    len(fila),
    help="Conversas urgentes ou que precisam de um atendente humano.",
    border=True,
)

# --- Gráficos ----------------------------------------------------------------
esquerda, direita = st.columns(2)

with esquerda:
    por_categoria = consultas.conversas_por_categoria(conexao)
    por_categoria["categoria"] = por_categoria["categoria"].map(NOMES_CATEGORIA)
    grafico_de_barras("Conversas por categoria", por_categoria, "categoria")

with direita:
    por_prioridade = consultas.conversas_por_prioridade(conexao)
    por_prioridade["prioridade"] = por_prioridade["prioridade"].map(NOMES_PRIORIDADE)
    grafico_de_barras("Conversas por prioridade", por_prioridade, "prioridade")

esquerda, direita = st.columns(2)

with esquerda:
    sentimento = consultas.distribuicao_sentimento(conexao)
    sentimento["sentimento"] = sentimento["sentimento"].map(NOMES_SENTIMENTO)
    grafico_de_barras("Sentimento dos clientes", sentimento, "sentimento")

with direita:
    st.subheader("Conversas por dia")
    por_dia = consultas.volume_por_dia(conexao)
    # Como data (e não texto), o eixo vira uma linha do tempo:
    # um dia sem conversas aparece como espaço vazio, em vez de sumir.
    por_dia["dia"] = pd.to_datetime(por_dia["dia"])
    # Aqui usamos o Altair (a biblioteca que o próprio Streamlit usa por baixo)
    # só para escrever as datas como 27/11: o st.bar_chart mostra "Fri 27", em inglês.
    grafico_dia = (
        alt.Chart(por_dia)
        .mark_bar(color=COR)
        .encode(
            x=alt.X("yearmonthdate(dia):T", title=None, axis=alt.Axis(format="%d/%m")),
            y=alt.Y("conversas:Q", title="Conversas"),
            tooltip=[alt.Tooltip("dia:T", title="Dia", format="%d/%m/%Y"), alt.Tooltip("conversas:Q", title="Conversas")],
        )
    )
    st.altair_chart(grafico_dia)
    with st.expander("Ver dados"):
        st.dataframe(por_dia, hide_index=True, column_config={"dia": st.column_config.DateColumn(format="DD/MM/YYYY")})

# --- Tabelas -----------------------------------------------------------------
COLUNAS_TABELA = {
    "conversa": st.column_config.NumberColumn("Nº", width="small"),
    "iniciada_em": st.column_config.DatetimeColumn("Início", format="DD/MM HH:mm"),
    "categoria": st.column_config.TextColumn("Categoria"),
    "prioridade": st.column_config.TextColumn("Prioridade"),
    "sentimento": st.column_config.TextColumn("Sentimento"),
    "mensagens": st.column_config.NumberColumn("Mensagens", width="small"),
    "resumo": st.column_config.TextColumn("Resumo", width="large"),
}


def preparar_tabela(tabela: pd.DataFrame) -> pd.DataFrame:
    """Troca os valores curtos do banco ("fraude_seguranca") pelos nomes de exibição."""
    tabela["iniciada_em"] = pd.to_datetime(tabela["iniciada_em"])
    for coluna, nomes in [
        ("categoria", NOMES_CATEGORIA),
        ("prioridade", NOMES_PRIORIDADE),
        ("sentimento", NOMES_SENTIMENTO),
    ]:
        if coluna in tabela.columns:
            tabela[coluna] = tabela[coluna].map(nomes)
    return tabela


st.subheader("Fila para atendimento humano")
st.caption("Urgentes primeiro; depois as mais recentes.")
st.dataframe(preparar_tabela(fila), hide_index=True, column_config=COLUNAS_TABELA)

st.subheader("Últimas conversas")
opcoes = ["Todas"] + list(NOMES_CATEGORIA)
escolha = st.selectbox(
    "Filtrar por categoria",
    opcoes,
    format_func=lambda valor: valor if valor == "Todas" else NOMES_CATEGORIA[valor],
)
ultimas = consultas.ultimas_conversas(conexao, categoria=None if escolha == "Todas" else escolha)
st.dataframe(preparar_tabela(ultimas), hide_index=True, column_config=COLUNAS_TABELA)

conexao.close()
