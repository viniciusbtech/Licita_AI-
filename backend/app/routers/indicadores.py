"""Indicadores e dados de gráficos (públicos, somente leitura)."""
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Connection

from app.db import get_conn
from app.schemas.indicadores import Distribuicao, Etapas, EvolucaoMensal, Kpis, Opcoes
from app.services import indicadores as svc
from app.services.filtros import Filtros, filtros_dep

router = APIRouter(tags=["indicadores"])


@router.get("/kpis", response_model=Kpis, summary="Cartões de indicadores")
def kpis(f: Filtros = Depends(filtros_dep), conn: Connection = Depends(get_conn)):
    return svc.kpis(conn, f)


@router.get("/graficos/distribuicao", response_model=Distribuicao,
            summary="Contagem e valor por categoria")
def distribuicao(
    por: Literal["modalidade", "situacao", "tipo", "demandante", "grupo", "setor",
                 "forma_contratacao"] = Query(...),
    f: Filtros = Depends(filtros_dep),
    conn: Connection = Depends(get_conn),
):
    return svc.distribuicao(conn, f, por)


@router.get("/graficos/evolucao-mensal", response_model=EvolucaoMensal,
            summary="Processos abertos por mês")
def evolucao_mensal(f: Filtros = Depends(filtros_dep), conn: Connection = Depends(get_conn)):
    return svc.evolucao_mensal(conn, f)


@router.get("/graficos/etapas", response_model=Etapas,
            summary="Permanência na etapa atual (gargalos)")
def etapas(f: Filtros = Depends(filtros_dep), conn: Connection = Depends(get_conn)):
    return svc.etapas(conn, f)


@router.get("/filtros", response_model=Opcoes, summary="Opções dos filtros e metadados")
def opcoes(conn: Connection = Depends(get_conn)):
    return svc.opcoes(conn)
