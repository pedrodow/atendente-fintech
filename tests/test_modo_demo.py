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
