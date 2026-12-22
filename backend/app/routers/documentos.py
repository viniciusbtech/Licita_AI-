"""Documentos do assistente (RAG), somente ADMIN: enviar, listar, reindexar e remover."""

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

from app.ai.config import ai_settings
from app.auth import admin_atual
from app.rag import ingestao, repositorio
from app.rag.config import rag_settings
from app.rag.ingestao import ArquivoRecusado, ConflitoDocumento, Embedder

router = APIRouter(prefix="/admin/documentos", tags=["documentos"],
                   dependencies=[Depends(admin_atual)])


def get_embedder() -> Embedder:
    return ingestao.embedder_padrao


def _publico(d: dict) -> dict:
    mensagem = d["mensagem"]
    if d["status"] == "INDEXADO" and d["embedding_model"] != ai_settings.embed_model:
        mensagem = "Modelo de embeddings desatualizado; reindexe o documento."
    return {
        "id": d["id"], "nome": d["nome"], "status": d["status"], "versao": d["versao"],
        "paginas": d["paginas"], "trechos": d["trechos"], "tamanho_bytes": d["tamanho_bytes"],
        "mensagem": mensagem, "atualizado_em": d["atualizado_em"],
        "embedding_model": d["embedding_model"],
    }


@router.post("", status_code=202)
async def enviar(
    tarefas: BackgroundTasks,
    arquivo: UploadFile = File(...),
    admin: dict = Depends(admin_atual),
    embedder: Embedder = Depends(get_embedder),
):
    try:
        nome = ingestao.nome_valido(arquivo.filename)
    except ArquivoRecusado as exc:
        raise HTTPException(415, str(exc)) from exc
    limite = rag_settings.rag_upload_max_mb * 1024 * 1024
    conteudo = await arquivo.read(limite + 1)
    if len(conteudo) > limite:
        raise HTTPException(413, f"arquivo maior que {rag_settings.rag_upload_max_mb} MB")
    try:
        reg = ingestao.registrar(nome, conteudo, admin["id"])
    except ArquivoRecusado as exc:
        raise HTTPException(422, str(exc)) from exc
    except ConflitoDocumento as exc:
        raise HTTPException(409, str(exc)) from exc
    if reg.precisa_processar:
        tarefas.add_task(ingestao.processar, reg.id, conteudo, embedder)
    return {"id": reg.id, "nome": nome, "acao": reg.acao, "status": reg.status,
            "versao": reg.versao}


@router.get("")
def listar() -> list[dict]:
    with ingestao.abrir_transacao() as conn:
        return [_publico(d) for d in repositorio.listar(conn)]


@router.get("/{doc_id}")
def detalhar(doc_id: int) -> dict:
    with ingestao.abrir_transacao() as conn:
        d = repositorio.obter(conn, doc_id)
    if d is None:
        raise HTTPException(404, "documento não encontrado")
    return _publico(d)


@router.post("/{doc_id}/reindexar", status_code=202)
def reindexar(
    doc_id: int, tarefas: BackgroundTasks, embedder: Embedder = Depends(get_embedder)
) -> dict:
    try:
        existe = ingestao.preparar_reindexacao(doc_id)
    except ConflitoDocumento as exc:
        raise HTTPException(409, str(exc)) from exc
    if not existe:
        raise HTTPException(404, "documento não encontrado")
    tarefas.add_task(ingestao.reindexar, doc_id, embedder)
    return {"id": doc_id, "status": "INDEXANDO"}


@router.delete("/{doc_id}", status_code=204)
def remover(doc_id: int) -> None:
    if not ingestao.remover(doc_id):
        raise HTTPException(404, "documento não encontrado")
