"""Página principal: chat do cliente com o atendente virtual.

Como o Streamlit funciona: a cada interação (mensagem enviada, botão clicado)
o script inteiro roda de novo, de cima a baixo. O que precisa sobreviver entre
essas execuções fica em st.session_state (memória da aba do navegador).
"""

import anthropic
import streamlit as st

from app import atendente, banco, config, dados_exemplo, modo_demo, visual

st.set_page_config(page_title="Banco Lume - Atendimento", page_icon=":material/local_fire_department:")
visual.aplicar_estilo()

# Perguntas prontas, mostradas enquanto a conversa está vazia: o visitante
# entende na hora o que o atendente sabe responder.
SUGESTOES = ["Qual o limite do Pix?", "Como tirar segunda via?", "Acho que caí num golpe"]

# Garante que o atendimento.db e as tabelas existem antes de qualquer uso.
conexao = banco.conectar()
banco.criar_tabelas(conexao)
# Banco vazio (ex.: o Streamlit Cloud reiniciou o app): gera os exemplos,
# para o painel nunca aparecer vazio.
if config.GERAR_DADOS_EXEMPLO:
    dados_exemplo.popular_se_vazio(conexao)

# Estado da sessão: criado só na primeira execução da aba.
if "mensagens" not in st.session_state:
    st.session_state.mensagens = []  # [{"autor": "cliente"|"atendente", "texto": ...}]
    st.session_state.conversa_id = None  # a conversa só nasce no banco na 1ª mensagem
    st.session_state.enviadas = 0  # conta TODAS as mensagens da aba, para o limite

visual.cabecalho(
    "Como podemos ajudar?",
    "Tire dúvidas sobre Pix, cartão e conta. As respostas seguem o manual de atendimento do banco.",
    # Aviso visível: sem chave, as respostas não vêm da IA.
    selo="Modo demonstração" if config.MODO_DEMO else "Atendimento com IA",
)
if config.MODO_DEMO:
    st.caption("Sem chave de API: respostas simples por palavras-chave.")
else:
    st.caption(f"Modelo: {config.MODELO_CLAUDE}")

with st.sidebar:
    # "Nova conversa" limpa a tela, mas NÃO zera o contador do limite:
    # senão bastaria clicar aqui para mandar mensagens sem fim.
    if st.button("Nova conversa", type="primary", icon=":material/add:", width="stretch"):
        st.session_state.mensagens = []
        st.session_state.conversa_id = None

# Reexibe o histórico (o Streamlit apaga a tela a cada execução).
for mensagem in st.session_state.mensagens:
    papel = "user" if mensagem["autor"] == "cliente" else "assistant"
    with st.chat_message(papel):
        st.markdown(mensagem["texto"])

# Limite de segurança: protege os créditos da API no app publicado.
limite_atingido = st.session_state.enviadas >= config.MAX_MENSAGENS_POR_SESSAO
if limite_atingido:
    st.info(
        f"Você chegou ao limite de {config.MAX_MENSAGENS_POR_SESSAO} mensagens desta "
        "demonstração. Obrigado por testar!"
    )

# Sugestões só com a conversa vazia. Ficam num st.empty() para sumirem
# na mesma hora em que a primeira pergunta é enviada.
sugestao = None
area_sugestoes = st.empty()
if not st.session_state.mensagens and not limite_atingido:
    with area_sugestoes.container():
        for coluna, texto in zip(st.columns(len(SUGESTOES)), SUGESTOES):
            if coluna.button(texto, width="stretch"):
                sugestao = texto

# A pergunta vem da caixa de texto OU de um botão de sugestão.
pergunta = st.chat_input("Digite sua dúvida sobre Pix, cartão ou conta", disabled=limite_atingido) or sugestao

if pergunta:
    area_sugestoes.empty()
    st.session_state.enviadas += 1

    # 1. Cria a conversa no banco na primeira mensagem.
    if st.session_state.conversa_id is None:
        st.session_state.conversa_id = banco.criar_conversa(conexao)
    conversa_id = st.session_state.conversa_id

    # 2. Salva e mostra a mensagem do cliente.
    banco.salvar_mensagem(conexao, conversa_id, "cliente", pergunta)
    st.session_state.mensagens.append({"autor": "cliente", "texto": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    # 3. Gera a resposta: IA com streaming, ou modo demonstração.
    with st.chat_message("assistant"):
        if config.MODO_DEMO:
            resposta = modo_demo.responder(pergunta)
            st.markdown(resposta)
        else:
            aviso = None
            # Do erro mais específico para o mais geral. Em qualquer erro, esta
            # mensagem é respondida pelo modo demonstração, com um aviso.
            try:
                resposta = st.write_stream(atendente.responder(st.session_state.mensagens))
            except anthropic.AuthenticationError:
                aviso = "A chave da API é inválida."
            except anthropic.RateLimitError:
                aviso = "A API recebeu pedidos demais agora."
            except anthropic.APIStatusError as erro:
                aviso = f"A API respondeu com erro {erro.status_code}."
            except anthropic.APIConnectionError:
                aviso = "Não foi possível conectar à API."

            if aviso:
                st.warning(f"{aviso} Respondendo em modo demonstração.")
                resposta = modo_demo.responder(pergunta)
                st.markdown(resposta)

    # 4. Salva a resposta do atendente.
    banco.salvar_mensagem(conexao, conversa_id, "atendente", resposta)
    st.session_state.mensagens.append({"autor": "atendente", "texto": resposta})

    # 5. Reclassifica a conversa inteira (a cada mensagem nova do cliente).
    classificacao = None
    modo = "demo"
    if not config.MODO_DEMO:
        with st.spinner("Classificando a conversa..."):
            try:
                classificacao = atendente.classificar(st.session_state.mensagens)
                modo = "ia"
            except anthropic.APIError:
                # A resposta ao cliente já saiu; se só a classificação falhar,
                # usamos as regras do modo demo. A coluna "modo" registra isso.
                classificacao = None
    if classificacao is None:  # modo demo, erro da API ou recusa do modelo
        classificacao = modo_demo.classificar(st.session_state.mensagens)
        modo = "demo"

    # model_dump() transforma o objeto Pydantic num dicionário; o ** passa
    # cada campo como argumento com o mesmo nome (categoria=..., prioridade=...).
    banco.salvar_classificacao(conexao, conversa_id, **classificacao.model_dump(), modo=modo)

# Barra lateral: a classificação atual desta conversa, lida do banco.
if st.session_state.conversa_id is not None:
    atual = banco.buscar_classificacao(conexao, st.session_state.conversa_id)
    if atual:
        with st.sidebar:
            st.html(visual.ficha_classificacao(atual))

conexao.close()
