"""Formato da classificação de uma conversa (Pydantic).

O mesmo modelo serve para dois lados:
- para a API: vira um JSON Schema, e a IA é obrigada a responder nesse formato;
- para o Python: valida a resposta e entrega um objeto com campos tipados.
"""

from typing import Literal

from pydantic import BaseModel, Field


class Classificacao(BaseModel):
    # Literal = só esses valores são aceitos. Se a IA (ou o modo demo)
    # devolver outro valor, o Pydantic recusa em vez de gravar lixo no banco.
    categoria: Literal["pix", "cartao", "conta", "emprestimo", "fraude_seguranca", "outros"]
    prioridade: Literal["baixa", "media", "alta", "urgente"]
    sentimento: Literal["positivo", "neutro", "negativo"]
    precisa_humano: bool
    resumo: str = Field(description="Resumo da conversa em uma frase, em português.")
