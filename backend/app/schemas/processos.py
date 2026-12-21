from datetime import date

from pydantic import BaseModel

from app.schemas.comum import Dinheiro


class ProcessoOut(BaseModel):
    numero_processo: str
    modalidade: str
    forma_contratacao: str
    objeto: str
    demandante: str
    tipo: str
    valor_estimado: Dinheiro | None
    valor_final: Dinheiro | None
    situacao: str
    grupo_situacao: str
    ativo: bool
    setor_atual: str
    data_abertura: date
    data_publicacao: date | None
    data_entrada_etapa: date | None
    data_ultima_movimentacao: date | None
    data_encerramento: date | None
    dias_em_aberto: int | None
    dias_sem_movimentacao: int | None
    em_alerta: bool
    dias_tramitacao: int | None
    natureza_dados: str
