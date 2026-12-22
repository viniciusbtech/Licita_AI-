"""Ingestão de PDFs: registro, extração, trechos, embeddings e troca atômica (T097–T101, T105).

O envio só registra o arquivo; `processar` roda depois (tarefa de fundo) e grava tudo numa
única transação, então uma falha nunca deixa trechos pela metade nem vetores órfãos.
"""

import hashlib
import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import PurePath

from sqlalchemy import Connection

from app.ai.config import ai_settings
from app.ai.embeddings import embed
from app.ai.llm import LimiteExcedido, LLMIndisponivel, Orcamento
from app.db import engine
from app.rag import repositorio as repo
from app.rag.chunks import dividir
from app.rag.extracao import PDFInvalido, extrair, tem_texto_util, validar_cabecalho

log = logging.getLogger("licita.rag")

Embedder = Callable[[list[str]], list[list[float]]]
NOME_MAX = 200

# A ingestão é restrita ao Administrador e tem teto próprio: não consome a cota do chat público.
# Unidades: textos no Gemini (cota gratuita de 1.000/dia) e lotes na Cloudflare. Vale por processo.
orcamento_ingestao = Orcamento(max_chamadas=1000, max_tokens=3_000_000)
# Ritmo legado do Gemini (a Cloudflare usa seus próprios lotes e tentativas).
embedder_padrao: Embedder = partial(
    embed, limite=orcamento_ingestao, ritmo_por_min=80, esperar_cota_s=120
)


class ConflitoDocumento(Exception):
    """Operação incompatível com o estado atual do documento (vira HTTP 409)."""


class ArquivoRecusado(Exception):
    """Nome ou conteúdo que não pode ser aceito (vira HTTP 415/422)."""


@dataclass(frozen=True)
class Registro:
    id: int
    acao: str  # criado | atualizado | reprocessado | inalterado
    status: str
    versao: int
    precisa_processar: bool


@contextmanager
def abrir_transacao() -> Iterator[Connection]:
    """Conexão própria com commit ao final. Os testes substituem este ponto."""
    with engine.begin() as conn:
        yield conn


def nome_valido(nome_bruto: str | None) -> str:
    nome = PurePath((nome_bruto or "").replace("\\", "/")).name.strip()
    if not nome.lower().endswith(".pdf") or len(nome) <= 4:
        raise ArquivoRecusado("tipo de arquivo não aceito; envie um .pdf")
    if len(nome) > NOME_MAX or any(ord(c) < 32 for c in nome):
        raise ArquivoRecusado("nome de arquivo inválido")
    return nome


def registrar(nome: str, conteudo: bytes, usuario_id: int | None) -> Registro:
    try:
        validar_cabecalho(conteudo)
    except PDFInvalido as exc:
        raise ArquivoRecusado(str(exc)) from exc
    h = hashlib.sha256(conteudo).hexdigest()
    with abrir_transacao() as conn:
        mesmo_hash = repo.obter_por_hash(conn, h)
        existente = repo.obter_por_nome(conn, nome)
        if mesmo_hash and mesmo_hash["nome"] != nome:
            raise ConflitoDocumento(f"conteúdo idêntico já cadastrado como “{mesmo_hash['nome']}”")
        if existente is None:
            doc_id = repo.criar(conn, nome, h, len(conteudo), usuario_id)
            return Registro(doc_id, "criado", "INDEXANDO", 1, True)
        if mesmo_hash and (
            existente["status"] == "SEM_TEXTO"
            or (existente["status"] == "INDEXADO"
                and existente["embedding_model"] == ai_settings.embed_model)
        ):
            return Registro(existente["id"], "inalterado", existente["status"],
                            existente["versao"], False)
        if not repo.assumir(conn, existente["id"]):
            raise ConflitoDocumento("este documento já está sendo indexado")
        acao = "reprocessado" if mesmo_hash else "atualizado"
        return Registro(existente["id"], acao, "INDEXANDO", existente["versao"], True)


def _mensagem(exc: Exception) -> str:
    if isinstance(exc, PDFInvalido):
        return str(exc)
    if isinstance(exc, (LLMIndisponivel, LimiteExcedido)):
        log.warning("indexação interrompida: %s %s", type(exc).__name__, exc)
        # sem trechos gravados não há o que reindexar: o arquivo precisa ser processado de novo
        return (
            "serviço de embeddings indisponível ou limite diário atingido; "
            "envie o PDF novamente ou rode o app.rag.cli depois"
        )
    log.exception("falha inesperada ao indexar documento")
    return "erro inesperado ao indexar"


def processar(
    doc_id: int, conteudo: bytes, embedder: Embedder | None = None
) -> None:
    """Tarefa de fundo: extrai, divide, gera vetores e troca a versão numa transação."""
    embedder = embedder or embedder_padrao
    try:
        paginas = extrair(conteudo)
        h = hashlib.sha256(conteudo).hexdigest()
        if not tem_texto_util(paginas):
            trechos, vetores, status = [], [], "SEM_TEXTO"
        else:
            trechos = dividir(paginas)
            vetores = embedder([t.texto for t in trechos]) if trechos else []
            status = "INDEXADO" if trechos else "SEM_TEXTO"
        with abrir_transacao() as conn:
            repo.gravar_versao(
                conn, doc_id, hash_novo=h, tamanho=len(conteudo), paginas=len(paginas),
                trechos=trechos, vetores=vetores, status=status,
            )
    except Exception as exc:  # noqa: BLE001 - qualquer falha deve sair de INDEXANDO
        mensagem = _mensagem(exc)
        with abrir_transacao() as conn:
            repo.registrar_falha(conn, doc_id, mensagem)


def preparar_reindexacao(doc_id: int) -> bool:
    """Reserva o documento; False se não existe. Levanta conflito se já está em andamento."""
    with abrir_transacao() as conn:
        doc = repo.obter(conn, doc_id)
        if doc is None:
            return False
        if doc["status"] == "SEM_TEXTO" or doc["trechos"] == 0:
            raise ConflitoDocumento("documento sem trechos; envie o PDF novamente")
        if not repo.assumir(conn, doc_id):
            raise ConflitoDocumento("este documento já está sendo indexado")
        return True


def reindexar(doc_id: int, embedder: Embedder | None = None) -> None:
    """Gera os vetores de novo a partir dos trechos já salvos (ex.: troca de modelo)."""
    embedder = embedder or embedder_padrao
    try:
        with abrir_transacao() as conn:
            trechos = repo.textos_atuais(conn, doc_id)
            doc = repo.obter(conn, doc_id)
        if doc is None:
            return
        vetores = embedder([t.texto for t in trechos])
        with abrir_transacao() as conn:
            repo.gravar_versao(
                conn, doc_id, hash_novo=None, tamanho=None, paginas=doc["paginas"] or 0,
                trechos=trechos, vetores=vetores, status="INDEXADO", manter_versao=True,
            )
    except Exception as exc:  # noqa: BLE001
        with abrir_transacao() as conn:
            repo.registrar_falha(conn, doc_id, _mensagem(exc))


def remover(doc_id: int) -> bool:
    with abrir_transacao() as conn:
        return repo.remover(conn, doc_id)
