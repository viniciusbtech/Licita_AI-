"""Importações (somente ADMIN): upload, histórico, detalhes e relatório de erros."""
import csv
import io
import time
from pathlib import PurePath

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse, Response
from sqlalchemy import Connection, text

from app.auth import admin_atual
from app.config import settings
from app.db import get_conn
from app.etl.loader import importar
from app.etl.reader import ArquivoInvalido
from app.etl.sheets import ErroFonte, baixar_aba

router = APIRouter(prefix="/admin/importacoes", tags=["importações"],
                   dependencies=[Depends(admin_atual)])

EXTENSOES = {".csv", ".xlsx"}
COLUNAS_LOTE = ("id, origem, arquivo, status, iniciado_em, finalizado_em, linhas_lidas, "
                "inseridos, atualizados, ignorados, com_erro")


_ultima_sync = 0.0


def _seguro_csv(valor: object) -> str:
    """Evita injeção de fórmulas ao abrir o relatório no Excel/Sheets."""
    s = "" if valor is None else str(valor)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


@router.post("", status_code=201)
async def enviar(
    arquivo: UploadFile = File(...),
    admin: dict = Depends(admin_atual),
    conn: Connection = Depends(get_conn),
):
    nome = PurePath(arquivo.filename or "").name
    ext = PurePath(nome).suffix.lower()
    if ext not in EXTENSOES:
        raise HTTPException(415, "tipo de arquivo não aceito; envie .csv ou .xlsx")
    limite = settings.upload_max_mb * 1024 * 1024
    conteudo = await arquivo.read(limite + 1)
    if len(conteudo) > limite:
        raise HTTPException(413, f"arquivo maior que {settings.upload_max_mb} MB")
    try:
        r = importar(conn, nome, conteudo, ext[1:].upper(), usuario_id=admin["id"])
    except ArquivoInvalido as exc:
        # o lote FALHOU já foi gravado; devolver resposta (sem exceção) para confirmar a transação
        return JSONResponse(status_code=422, content={"detail": str(exc)})
    return {"lote_id": r.lote_id, "linhas_lidas": r.linhas_lidas, "inseridos": r.inseridos,
            "atualizados": r.atualizados, "ignorados": r.ignorados, "com_erro": r.com_erro}


@router.post("/sincronizar")
def sincronizar(
    admin: dict = Depends(admin_atual),
    conn: Connection = Depends(get_conn),
):
    """Importa cada aba da planilha configurada pelo mesmo ETL (um lote por aba)."""
    global _ultima_sync
    gids = [g.strip() for g in settings.sheets_gids.split(",") if g.strip()]
    if not settings.sheets_id or not gids:
        raise HTTPException(503, "sincronização com o Google Sheets não configurada")
    agora = time.monotonic()
    espera = settings.sync_intervalo_s - (agora - _ultima_sync)
    if espera > 0:
        raise HTTPException(429, f"aguarde {int(espera) + 1}s para sincronizar de novo",
                            headers={"Retry-After": str(int(espera) + 1)})
    _ultima_sync = agora

    limite = settings.upload_max_mb * 1024 * 1024
    abas, ok = [], 0
    for gid in gids:
        item: dict = {"gid": gid}
        try:
            conteudo = baixar_aba(settings.sheets_id, gid, limite)
            r = importar(conn, f"sheets_{gid}.csv", conteudo, "GOOGLE_SHEETS",
                         usuario_id=admin["id"])
            item.update(lote_id=r.lote_id, status="CONCLUIDO", linhas_lidas=r.linhas_lidas,
                        inseridos=r.inseridos, atualizados=r.atualizados,
                        ignorados=r.ignorados, com_erro=r.com_erro)
            ok += 1
        except (ErroFonte, ArquivoInvalido) as exc:
            item.update(status="FALHOU", erro=str(exc))
        abas.append(item)
    if ok == 0:
        return JSONResponse(status_code=502, content={"detail": "nenhuma aba pôde ser importada",
                                                      "abas": abas})
    totais = {k: sum(a.get(k, 0) for a in abas) for k in
              ("linhas_lidas", "inseridos", "atualizados", "ignorados", "com_erro")}
    return {"abas": abas, **totais}


@router.get("")
def listar(
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
    conn: Connection = Depends(get_conn),
):
    total = conn.execute(text("SELECT count(*) FROM lote_importacao")).scalar_one()
    itens = conn.execute(
        text(f"SELECT {COLUNAS_LOTE} FROM lote_importacao ORDER BY id DESC "
             "LIMIT :t OFFSET :o"),
        {"t": tamanho, "o": (pagina - 1) * tamanho},
    ).mappings().all()
    return {"total": total, "pagina": pagina, "tamanho": tamanho, "itens": [dict(i) for i in itens]}


def _lote_ou_404(conn: Connection, lote_id: int) -> dict:
    lote = conn.execute(
        text(f"SELECT {COLUNAS_LOTE} FROM lote_importacao WHERE id=:i"), {"i": lote_id}
    ).mappings().first()
    if lote is None:
        raise HTTPException(404, "importação não encontrada")
    return dict(lote)


@router.get("/{lote_id}")
def detalhe(lote_id: int, conn: Connection = Depends(get_conn)):
    return _lote_ou_404(conn, lote_id)


@router.get("/{lote_id}/erros")
def erros(
    lote_id: int,
    formato: str = Query("json", pattern="^(json|csv)$"),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(50, ge=1, le=500),
    conn: Connection = Depends(get_conn),
):
    _lote_ou_404(conn, lote_id)
    if formato == "csv":
        linhas = conn.execute(
            text("SELECT linha, campo, mensagem, valor_bruto FROM erro_importacao "
                 "WHERE lote_id=:i ORDER BY linha, id"), {"i": lote_id},
        ).all()
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["linha", "campo", "mensagem", "valor_bruto"])
        for lin in linhas:
            w.writerow([_seguro_csv(c) for c in lin])
        return Response(
            buf.getvalue().encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="erros_lote_{lote_id}.csv"'},
        )
    total = conn.execute(
        text("SELECT count(*) FROM erro_importacao WHERE lote_id=:i"), {"i": lote_id}
    ).scalar_one()
    itens = conn.execute(
        text("SELECT linha, campo, mensagem, valor_bruto FROM erro_importacao "
             "WHERE lote_id=:i ORDER BY linha, id LIMIT :t OFFSET :o"),
        {"i": lote_id, "t": tamanho, "o": (pagina - 1) * tamanho},
    ).mappings().all()
    return {"total": total, "pagina": pagina, "tamanho": tamanho, "itens": [dict(i) for i in itens]}
