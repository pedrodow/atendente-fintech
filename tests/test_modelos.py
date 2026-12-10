"""Testes do modelo Pydantic da classificação."""

import pytest
from pydantic import ValidationError

from app.modelos import Classificacao


def test_classificacao_valida_e_aceita():
    c = Classificacao(
        categoria="pix", prioridade="baixa", sentimento="neutro", precisa_humano=False, resumo="Dúvida."
    )

    assert c.model_dump()["categoria"] == "pix"


def test_categoria_fora_da_lista_e_recusada():
    # O Literal só aceita as 6 categorias combinadas; "investimento" não está entre elas.
    with pytest.raises(ValidationError):
        Classificacao(
            categoria="investimento", prioridade="baixa", sentimento="neutro",
            precisa_humano=False, resumo="Dúvida.",
        )


def test_campo_faltando_e_recusado():
    with pytest.raises(ValidationError):
        Classificacao(categoria="pix", prioridade="baixa", sentimento="neutro", precisa_humano=False)
