"""Testes das respostas do modo demonstração (sem API)."""

from app import modo_demo


def test_normalizar_tira_acento_pontuacao_e_maiuscula():
    assert modo_demo.normalizar("Cartão BLOQUEADO!") == "cartao bloqueado"


def test_pergunta_de_pix_fala_do_limite():
    resposta = modo_demo.responder("Qual o limite do Pix à noite?")

    assert "R$ 1.000,00" in resposta


def test_golpe_tem_prioridade_sobre_pix():
    # A mensagem fala de Pix, mas golpe é mais grave e precisa vencer.
    resposta = modo_demo.responder("Caí num golpe no Pix")

    assert "Bloquear cartão" in resposta
    assert "urgente" in resposta


def test_cliente_oferecendo_senha_e_orientado_a_nao_enviar():
    resposta = modo_demo.responder("Quer que eu mande minha senha?")

    assert "nunca" in resposta.lower()


def test_pix_por_engano_cita_o_med_e_o_prazo():
    resposta = modo_demo.responder("Mandei um pix pra pessoa errada")

    assert "MED" in resposta
    assert "80 dias" in resposta


def test_palavra_com_acento_casa_com_a_regra():
    resposta = modo_demo.responder("Quero a segunda via do cartão")

    assert "segunda via" in resposta


def test_assunto_fora_do_manual_vai_para_humano():
    resposta = modo_demo.responder("Vocês vendem seguro de carro?")

    assert resposta == modo_demo.RESPOSTA_PADRAO
    assert "atendente humano" in resposta


def test_palavra_chave_so_casa_no_comeco_da_palavra():
    # "pix" no começo de uma palavra casa; no meio de outra palavra, não.
    assert modo_demo.contem_palavra("meu pix caiu", "pix")
    assert not modo_demo.contem_palavra("apixonado", "pix")


# --- Classificação por regras ---


def conversa(texto_cliente):
    """Monta uma conversa de uma pergunta, com a resposta do próprio modo demo."""
    return [
        {"autor": "cliente", "texto": texto_cliente},
        {"autor": "atendente", "texto": modo_demo.responder(texto_cliente)},
    ]


def test_golpe_e_fraude_urgente_e_vai_para_humano():
    c = modo_demo.classificar(conversa("Caí num golpe no Pix"))

    assert c.categoria == "fraude_seguranca"
    assert c.prioridade == "urgente"
    assert c.precisa_humano is True


def test_duvida_simples_de_pix_e_baixa_e_neutra():
    c = modo_demo.classificar(conversa("Qual o limite do Pix?"))

    assert (c.categoria, c.prioridade, c.sentimento, c.precisa_humano) == ("pix", "baixa", "neutro", False)


def test_cliente_irritado_e_negativo_e_prioridade_alta():
    c = modo_demo.classificar(conversa("Que absurdo, não consigo pagar a fatura"))

    assert c.categoria == "cartao"
    assert c.sentimento == "negativo"
    assert c.prioridade == "alta"


def test_pix_por_engano_e_prioridade_media():
    c = modo_demo.classificar(conversa("Mandei um pix pra pessoa errada"))

    assert c.categoria == "pix"
    assert c.prioridade == "media"


def test_agradecimento_e_positivo_e_nao_vai_para_humano():
    c = modo_demo.classificar(conversa("Obrigado, resolveu!"))

    assert c.sentimento == "positivo"
    assert c.precisa_humano is False


def test_assunto_fora_do_manual_vai_para_humano():
    c = modo_demo.classificar(conversa("Vocês vendem seguro de carro?"))

    assert c.categoria == "outros"
    assert c.precisa_humano is True


def test_classificacao_olha_a_conversa_inteira():
    # Começou com dúvida de Pix e virou golpe: a conversa inteira vira fraude.
    historico = conversa("Qual o limite do Pix?") + conversa("Acho que caí num golpe")

    assert modo_demo.classificar(historico).categoria == "fraude_seguranca"


def test_resumo_cita_a_fala_que_definiu_a_categoria():
    historico = [
        {"autor": "cliente", "texto": "Qual o limite do Pix?"},
        {"autor": "atendente", "texto": "O limite é R$ 5.000,00 de dia."},
        {"autor": "cliente", "texto": "Acho que caí num golpe"},
    ]

    classificacao = modo_demo.classificar(historico)

    assert classificacao.categoria == "fraude_seguranca"
    assert "caí num golpe" in classificacao.resumo
