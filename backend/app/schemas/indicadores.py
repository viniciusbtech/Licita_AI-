from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.comum import Dinheiro


class Kpis(BaseModel):
    total_processos: int
    ativos: int
    valor_total_estimado: Dinheiro
    valor_ativos: Dinheiro
    valor_final_total: Dinheiro
    tempo_medio_em_aberto_dias: float | None
    mediana_em_aberto_dias: float | None
    tempo_medio_tramitacao_dias: float | None
    mediana_tramitacao_dias: float | None
    em_alerta: int
    alerta_dias: int
    data_referencia: date
    por_grupo: dict[str, int]
    # itens que ficaram fora de algum cálculo por falta de dado
    sem_valor_estimado: int
    ativos_sem_movimentacao: int


class ItemDistribuicao(BaseModel):
    chave: str
    quantidade: int
    valor_estimado: Dinheiro


class Distribuicao(BaseModel):
    por: str
    itens: list[ItemDistribuicao]


class PontoMensal(BaseModel):
    mes: str  # AAAA-MM
    quantidade: int
    valor_estimado: Dinheiro


class EvolucaoMensal(BaseModel):
    itens: list[PontoMensal]


class EtapaOut(BaseModel):
    situacao: str
    setor_atual: str
    quantidade: int
    dias_medios_na_etapa: float | None
    dias_maximo_na_etapa: int | None
    em_alerta: int


class Etapas(BaseModel):
    data_referencia: date
    itens: list[EtapaOut]


class OpcaoSituacao(BaseModel):
    situacao: str
    grupo: str


class Periodo(BaseModel):
    inicio: date | None
    fim: date | None


class Opcoes(BaseModel):
    modalidades: list[str]
    situacoes: list[OpcaoSituacao]
    grupos: list[str]
    tipos: list[str]
    demandantes: list[str]
    setores: list[str]
    periodo: Periodo
    total_geral: int
    ultima_atualizacao: datetime | None
    data_referencia: date
    alerta_dias: int
