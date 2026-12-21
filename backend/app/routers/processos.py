"""Consulta pública (somente leitura) de processos e exportação CSV."""
import csv
import io
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import Connection

from app.csvsafe import seguro_csv
from app.db import get_conn
from app.etl import parsing as p
from app.schemas.comum import Pagina
from app.schemas.processos import ProcessoOut
from app.services import processos as svc
from app.services.filtros import Filtros, filtros_dep

router = APIRouter(prefix="/processos", tags=["processos"])

LIMITE_EXPORTACAO = 50_000
CAMPOS_EXPORT = [
    ("numero_processo", "Número do processo"), ("modalidade", "Modalidade"),
    ("forma_contratacao", "Forma de contratação"), ("objeto", "Objeto"),
    ("demandante", "Demandante"), ("tipo", "Tipo"), ("valor_estimado", "Valor estimado"),
    ("valor_final", "Valor final"), ("situacao", "Situação"), ("setor_atual", "Setor atual"),
    ("data_abertura", "Data de abertura"), ("data_ultima_movimentacao", "Última movimentação"),
    ("dias_sem_movimentacao", "Dias sem movimentação"), ("em_alerta", "Em alerta"),
    ("data_encerramento", "Data de encerramento"),
]
TEXTOS = {"numero_processo", "modalidade", "forma_contratacao", "objeto", "demandante", "tipo",
          "situacao", "setor_atual"}
Ordenar = Query("data_abertura", description="Coluna: " + ", ".join(sorted(svc.ORDENAVEIS)))
Ordem = Query("desc", pattern="^(asc|desc)$")


def _ordenacao(ordenar_por: str) -> str:
    if ordenar_por not in svc.ORDENAVEIS:
        raise HTTPException(422, f"ordenar_por inválido: {ordenar_por}")
    return ordenar_por


@router.get("", response_model=Pagina[ProcessoOut], summary="Lista processos (paginada)")
def listar(
    f: Filtros = Depends(filtros_dep),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
    ordenar_por: str = Ordenar,
    ordem: str = Ordem,
    conn: Connection = Depends(get_conn),
):
    total, itens = svc.listar(conn, f, pagina, tamanho, _ordenacao(ordenar_por), ordem)
    return {"total": total, "pagina": pagina, "tamanho": tamanho, "itens": itens}


def _formatar(campo: str, v: object) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "Sim" if v else "Não"
    if isinstance(v, Decimal):
        return f"{v:.2f}".replace(".", ",")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    return seguro_csv(v) if campo in TEXTOS else str(v)


@router.get("/exportar.csv", summary="Exporta o resultado filtrado completo em CSV")
def exportar(
    f: Filtros = Depends(filtros_dep),
    ordenar_por: str = Ordenar,
    ordem: str = Ordem,
    conn: Connection = Depends(get_conn),
):
    linhas = list(svc.iterar_para_exportacao(
        conn, f, LIMITE_EXPORTACAO + 1, _ordenacao(ordenar_por), ordem))
    truncado = len(linhas) > LIMITE_EXPORTACAO
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow([rotulo for _, rotulo in CAMPOS_EXPORT])
    for r in linhas[:LIMITE_EXPORTACAO]:
        w.writerow([_formatar(c, r[c]) for c, _ in CAMPOS_EXPORT])
    return Response(
        buf.getvalue().encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="processos.csv"',
            "X-Total-Exportado": str(min(len(linhas), LIMITE_EXPORTACAO)),
            "X-Truncado": "true" if truncado else "false",
        },
    )


@router.get("/{modalidade}/{numero_processo:path}", response_model=ProcessoOut,
            summary="Detalhe de um processo")
def detalhe(modalidade: str, numero_processo: str, conn: Connection = Depends(get_conn)):
    try:
        mod = p.norm_modalidade(modalidade)
    except p.ValorInvalido:
        raise HTTPException(404, "processo não encontrado") from None
    proc = svc.obter(conn, mod, numero_processo)
    if proc is None:
        raise HTTPException(404, "processo não encontrado")
    return proc
