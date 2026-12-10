"""Testes das partes do atendente que NÃO chamam a API (montagem do pedido)."""

from app import atendente


def test_historico_vira_formato_da_api():
    historico = [
        {"autor": "cliente", "texto": "Oi"},
        {"autor": "atendente", "texto": "Olá! Como posso ajudar?"},
        {"autor": "cliente", "texto": "Qual o limite do Pix?"},
    ]

    mensagens = atendente.montar_mensagens(historico)

    assert mensagens == [
        {"role": "user", "content": "Oi"},
        {"role": "assistant", "content": "Olá! Como posso ajudar?"},
        {"role": "user", "content": "Qual o limite do Pix?"},
    ]


def test_system_tem_instrucoes_manual_e_cache():
    system = atendente.montar_system()
    texto = system[0]["text"]

    assert "Nunca peça senha" in texto
    assert "Manual de Atendimento - Banco Lume" in texto
    assert system[0]["cache_control"] == {"type": "ephemeral"}


def test_transcricao_junta_a_conversa_num_texto_so():
    historico = [
        {"autor": "cliente", "texto": "Caí num golpe"},
        {"autor": "atendente", "texto": "Bloqueie o cartão."},
    ]

    assert atendente.montar_transcricao(historico) == (
        "<conversa>\nCliente: Caí num golpe\nAtendente: Bloqueie o cartão.\n</conversa>"
    )
