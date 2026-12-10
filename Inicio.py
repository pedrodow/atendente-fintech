"""Página principal (chat do cliente). Por enquanto só a base da Etapa 1."""

import streamlit as st

from app import banco, config

st.set_page_config(page_title="Banco Ipê - Atendimento", page_icon="🌳")

# Garante que o atendimento.db e as tabelas existem antes de qualquer uso.
conexao = banco.conectar()
banco.criar_tabelas(conexao)

st.title("Banco Ipê - Atendimento virtual")

# Aviso visível: sem chave, as respostas não vêm da IA.
if config.MODO_DEMO:
    st.info("Modo demonstração: sem chave de API, respostas simples por palavras-chave.")
else:
    st.caption(f"Modelo: {config.MODELO_CLAUDE}")
