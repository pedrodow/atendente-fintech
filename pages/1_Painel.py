"""Painel de métricas do atendimento.

Todos os números vêm das consultas SQL de app/consultas.py. Esta página só
decide COMO mostrar (gráfico, número ou tabela).
"""

import altair as alt
import pandas as pd
import streamlit as st

from app import banco, config, consultas, dados_exemplo, visual

# Altura fixa dos cartões de gráfico da primeira linha: assim os três
# terminam na mesma altura, sem buracos no layout.
ALTURA_CARTAO = 360


def barras(dados: pd.DataFrame, coluna: str, destaque: str) -> alt.Chart:
    """Barras deitadas com o número na ponta; só a barra `destaque` fica colorida.

    Uma cor de destaque e o resto neutro: o olho vai direto para o que pede ação
    (a categoria que mais gera atendimento, os urgentes, os insatisfeitos).
    """
    ordem = list(dados[coluna])  # mantém a ordem que veio do ORDER BY do SQL
    base = alt.Chart(dados).encode(
        # minExtent reserva 120px para os nomes, para "Fraude e segurança" não ser cortado.
        y=alt.Y(f"{coluna}:N", sort=ordem, title=None, axis=alt.Axis(ticks=False, domain=False, labelPadding=8, labelLimit=160, minExtent=120)),
        x=alt.X("conversas:Q", title=None, axis=None),  # o número já está na ponta da barra
        tooltip=[alt.Tooltip(f"{coluna}:N", title=coluna.capitalize()), alt.Tooltip("conversas:Q", title="Conversas")],
    )
    cor = alt.condition(alt.datum[coluna] == destaque, alt.value(visual.DESTAQUE), alt.value(visual.NEUTRO))
    barra = base.mark_bar(cornerRadiusEnd=4, height=18).encode(color=cor)
    numero = base.mark_text(align="left", dx=6, fontWeight=600, color=visual.TINTA).encode(text="conversas:Q")
    # padding à direita: espaço fixo para o número da barra mais comprida não ser cortado.
    return (barra + numero).properties(height=34 * len(dados), padding={"right": 28})


def cartao_de_barras(titulo: str, dados: pd.DataFrame, coluna: str, destaque: str) -> None:
    """Um cartão com título, gráfico e a mesma tabela num "Ver dados"."""
    with st.container(border=True, height=ALTURA_CARTAO):
        st.html(f'<p class="cartao-titulo">{titulo}</p>')
        st.altair_chart(barras(dados, coluna, destaque))
        with st.expander("Ver dados"):
            st.dataframe(dados, hide_index=True)


st.set_page_config(page_title="Banco Lume - Painel", page_icon=":material/monitoring:", layout="wide")
visual.aplicar_estilo()

conexao = banco.conectar()
banco.criar_tabelas(conexao)
if config.GERAR_DADOS_EXEMPLO:
    dados_exemplo.popular_se_vazio(conexao)

total = consultas.totais(conexao)
visual.cabecalho(
    "Painel de atendimento",
    "O que os clientes perguntam, como eles se sentem e quem precisa de um atendente humano.",
    selo="Dados de exemplo" if total["conversas_exemplo"] > 0 else None,
)

if total["conversas"] == 0:
    st.info("Ainda não há conversas. Converse no chat para ver as métricas aqui.")
    conexao.close()
    st.stop()

# --- Consultas ----------------------------------------------------------------
fila = consultas.fila_atendimento_humano(conexao)
negativo = consultas.percentual_negativo(conexao)
por_categoria = consultas.conversas_por_categoria(conexao)
por_categoria["categoria"] = por_categoria["categoria"].map(visual.NOMES_CATEGORIA)
por_prioridade = consultas.conversas_por_prioridade(conexao)
por_prioridade["prioridade"] = por_prioridade["prioridade"].map(visual.NOMES_PRIORIDADE)
sentimento = consultas.distribuicao_sentimento(conexao)
sentimento["sentimento"] = sentimento["sentimento"].map(visual.NOMES_SENTIMENTO)
por_dia = consultas.volume_por_dia(conexao)

negativo_texto = f"{negativo:.1f}%".replace(".", ",")

# --- Conclusão em uma frase -----------------------------------------------------
# Quem abre o painel lê primeiro a conclusão; os gráficos vêm para comprová-la.
# A primeira linha de por_categoria é a maior, por causa do ORDER BY ... DESC.
lider = por_categoria.iloc[0]
st.html(
    f'<p class="conclusao"><strong>{lider["categoria"]} lidera os atendimentos</strong> '
    f'({lider["conversas"]} de {total["conversas"]} conversas). '
    f"<strong>{negativo_texto} dos clientes</strong> saíram insatisfeitos e "
    f"<strong>{len(fila)} conversas</strong> aguardam um atendente humano.</p>"
)
if total["conversas_exemplo"] > 0:
    st.caption(
        f"{total['conversas_exemplo']} das {total['conversas']} conversas são dados de exemplo "
        "fictícios, criados para demonstração."
    )

# --- Números principais ---------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)
col1.metric("Conversas", total["conversas"])
col2.metric("Mensagens", total["mensagens"])
col3.metric("Insatisfeitos", negativo_texto, help="Porcentagem das conversas com sentimento negativo.")
col4.metric("Fila para humano", len(fila), help="Conversas urgentes ou que precisam de um atendente humano.")

# --- Gráficos -------------------------------------------------------------------
col1, col2, col3 = st.columns(3)
with col1:
    cartao_de_barras("Conversas por categoria", por_categoria, "categoria", destaque=lider["categoria"])
with col2:
    cartao_de_barras("Conversas por prioridade", por_prioridade, "prioridade", destaque="Urgente")
with col3:
    cartao_de_barras("Sentimento dos clientes", sentimento, "sentimento", destaque="Negativo")

with st.container(border=True):
    st.html('<p class="cartao-titulo">Conversas por dia</p>')
    # Como data (e não texto), o eixo vira uma linha do tempo:
    # um dia sem conversas aparece como espaço vazio, em vez de sumir.
    por_dia["dia"] = pd.to_datetime(por_dia["dia"])
    grafico_dia = (
        alt.Chart(por_dia)
        .mark_bar(color=visual.VIOLETA, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            # format="%d/%m" escreve 27/11; o padrão seria "Fri 27", em inglês.
            x=alt.X("yearmonthdate(dia):T", title=None, axis=alt.Axis(format="%d/%m", ticks=False, domain=False)),
            y=alt.Y("conversas:Q", title=None, axis=alt.Axis(tickMinStep=1, domain=False, ticks=False)),
            tooltip=[alt.Tooltip("dia:T", title="Dia", format="%d/%m/%Y"), alt.Tooltip("conversas:Q", title="Conversas")],
        )
        .properties(height=220)
    )
    st.altair_chart(grafico_dia)
    with st.expander("Ver dados"):
        st.dataframe(por_dia, hide_index=True, column_config={"dia": st.column_config.DateColumn(format="DD/MM/YYYY")})

# --- Tabelas --------------------------------------------------------------------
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
        ("categoria", visual.NOMES_CATEGORIA),
        ("prioridade", visual.NOMES_PRIORIDADE),
        ("sentimento", visual.NOMES_SENTIMENTO),
    ]:
        if coluna in tabela.columns:
            tabela[coluna] = tabela[coluna].map(nomes)
    return tabela


st.subheader("Fila para atendimento humano")
st.caption("Urgentes primeiro; depois as mais recentes.")
st.dataframe(preparar_tabela(fila), hide_index=True, column_config=COLUNAS_TABELA)

st.subheader("Últimas conversas")
opcoes = ["Todas"] + list(visual.NOMES_CATEGORIA)
escolha = st.selectbox(
    "Filtrar por categoria",
    opcoes,
    format_func=lambda valor: valor if valor == "Todas" else visual.NOMES_CATEGORIA[valor],
)
ultimas = consultas.ultimas_conversas(conexao, categoria=None if escolha == "Todas" else escolha)
st.dataframe(preparar_tabela(ultimas), hide_index=True, column_config=COLUNAS_TABELA)

conexao.close()
