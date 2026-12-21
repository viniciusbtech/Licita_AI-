from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, PlainSerializer

# Valores monetários saem como número JSON com até 2 casas (nunca string nem notação científica).
Dinheiro = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float,
                                              when_used="json")]
T = TypeVar("T")


class Pagina(BaseModel, Generic[T]):
    total: int
    pagina: int
    tamanho: int
    itens: list[T]
