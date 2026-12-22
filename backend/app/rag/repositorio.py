"""Acesso ao PostgreSQL/pgvector. Só SQL parametrizado e fixo (nada gerado pelo modelo)."""

from dataclasses import dataclass

from sqlalchemy import Connection, text

from app.ai.config import ai_settings
from app.rag.chunks import Trecho
from app.rag.config import rag_settings

COLUNAS = (
    "d.id, d.nome, d.titulo, d.hash_sha256, d.paginas, d.status, d.versao, d.tamanho_bytes, "
    "d.mensagem, d.criado_em, d.atualizado_em, d.embedding_model, "
    "(SELECT count(*) FROM documento_trecho t WHERE t.documento_id = d.id "
    "AND t.versao = d.versao) AS trechos"
)


@dataclass(frozen=True)
class Achado:
    documento_id: int
    documento: str
    pagina: int
    texto: str
    distancia: float


def vetor_sql(v: list[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in v) + "]"


def obter(conn: Connection, doc_id: int) -> dict | None:
    r = conn.execute(
        text(f"SELECT {COLUNAS} FROM documento d WHERE d.id = :i"), {"i": doc_id}
    ).mappings().first()
    return dict(r) if r else None


def obter_por_nome(conn: Connection, nome: str) -> dict | None:
    r = conn.execute(
        text(f"SELECT {COLUNAS} FROM documento d WHERE d.nome = :n"), {"n": nome}
    ).mappings().first()
    return dict(r) if r else None


def obter_por_hash(conn: Connection, h: str) -> dict | None:
    r = conn.execute(
        text(f"SELECT {COLUNAS} FROM documento d WHERE d.hash_sha256 = :h"), {"h": h}
    ).mappings().first()
    return dict(r) if r else None


def listar(conn: Connection) -> list[dict]:
    rows = conn.execute(text(f"SELECT {COLUNAS} FROM documento d ORDER BY d.nome")).mappings()
    return [dict(r) for r in rows]


def criar(conn: Connection, nome: str, h: str, tamanho: int, usuario_id: int | None) -> int:
    return conn.execute(
        text(
            "INSERT INTO documento (nome, titulo, hash_sha256, tamanho_bytes, enviado_por, status) "
            "VALUES (:n, :n, :h, :t, :u, 'INDEXANDO') RETURNING id"
        ),
        {"n": nome, "h": h, "t": tamanho, "u": usuario_id},
    ).scalar_one()


def assumir(conn: Connection, doc_id: int) -> bool:
    """Reserva o documento para indexar (evita duas indexações simultâneas)."""
    r = conn.execute(
        text(
            "UPDATE documento SET status = 'INDEXANDO', mensagem = NULL, atualizado_em = now() "
            "WHERE id = :i AND (status <> 'INDEXANDO' "
            "OR atualizado_em < now() - make_interval(mins => :min)) RETURNING id"
        ),
        {"i": doc_id, "min": rag_settings.rag_indexacao_expira_min},
    ).first()
    return r is not None


def gravar_versao(
    conn: Connection,
    doc_id: int,
    *,
    hash_novo: str | None,
    tamanho: int | None,
    paginas: int,
    trechos: list[Trecho],
    vetores: list[list[float]],
    status: str,
    manter_versao: bool = False,
) -> int:
    """Troca a versão indexada em UMA transação: a antiga só sai quando a nova está pronta."""
    doc = conn.execute(
        text("SELECT versao, hash_sha256 FROM documento WHERE id = :i FOR UPDATE"), {"i": doc_id}
    ).first()
    if doc is None:
        raise LookupError("documento removido durante a indexação")
    existe_antiga = conn.execute(
        text("SELECT 1 FROM documento_trecho WHERE documento_id = :i LIMIT 1"), {"i": doc_id}
    ).first()
    # Reindexar (mesmo arquivo) mantém a versão; trocar o arquivo de um documento já indexado
    # sobe a versão; a primeira indexação fica na versão do registro.
    mudou_arquivo = hash_novo is not None and hash_novo != doc.hash_sha256
    nova = doc.versao + 1 if existe_antiga and mudou_arquivo and not manter_versao else doc.versao
    conn.execute(text("DELETE FROM documento_trecho WHERE documento_id = :i"), {"i": doc_id})
    if trechos:
        conn.execute(
            text(
                "INSERT INTO documento_trecho "
                "(documento_id, versao, ordem, pagina, texto, embedding) "
                "VALUES (:d, :v, :o, :p, :t, CAST(:e AS vector))"
            ),
            [
                {"d": doc_id, "v": nova, "o": t.ordem, "p": t.pagina, "t": t.texto,
                 "e": vetor_sql(v)}
                for t, v in zip(trechos, vetores, strict=True)
            ],
        )
    conn.execute(
        text(
            "UPDATE documento SET versao = :v, status = :s, paginas = :pg, mensagem = NULL, "
            "embedding_model = :modelo, hash_sha256 = COALESCE(:h, hash_sha256), "
            "tamanho_bytes = COALESCE(:tam, tamanho_bytes), atualizado_em = now() WHERE id = :i"
        ),
        {"v": nova, "s": status, "pg": paginas, "h": hash_novo, "tam": tamanho, "i": doc_id,
         "modelo": ai_settings.embed_model if trechos else None},
    )
    return nova


def registrar_falha(conn: Connection, doc_id: int, mensagem: str) -> None:
    """Falha na indexação: com versão anterior servível, ela continua valendo."""
    conn.execute(
        text(
            "UPDATE documento SET mensagem = :m, atualizado_em = now(), status = CASE WHEN EXISTS "
            "(SELECT 1 FROM documento_trecho t WHERE t.documento_id = documento.id "
            "AND t.versao = documento.versao) THEN 'INDEXADO' ELSE 'FALHOU' END WHERE id = :i"
        ),
        {"m": mensagem[:300], "i": doc_id},
    )


def textos_atuais(conn: Connection, doc_id: int) -> list[Trecho]:
    rows = conn.execute(
        text(
            "SELECT t.ordem, t.pagina, t.texto FROM documento_trecho t "
            "JOIN documento d ON d.id = t.documento_id AND d.versao = t.versao "
            "WHERE d.id = :i ORDER BY t.ordem"
        ),
        {"i": doc_id},
    )
    return [Trecho(r.ordem, r.pagina, r.texto) for r in rows]


def remover(conn: Connection, doc_id: int) -> bool:
    """Os vetores saem junto (ON DELETE CASCADE)."""
    return conn.execute(
        text("DELETE FROM documento WHERE id = :i RETURNING id"), {"i": doc_id}
    ).first() is not None


_BUSCA_HIBRIDA = """
WITH elegiveis AS (
    SELECT t.id, d.id AS doc_id, d.nome, t.pagina, t.texto, t.tsv, t.embedding
    FROM documento_trecho t JOIN documento d ON d.id = t.documento_id AND d.versao = t.versao
    WHERE d.status IN ('INDEXADO', 'INDEXANDO') AND d.embedding_model = :modelo
),
q AS (
    SELECT replace(plainto_tsquery('portuguese', :q)::text, ' & ', ' | ')::tsquery AS tq
),
vet AS (
    SELECT id, row_number() OVER (ORDER BY embedding <=> CAST(:v AS vector)) AS r
    FROM elegiveis ORDER BY embedding <=> CAST(:v AS vector) LIMIT :n
),
pal AS (
    SELECT e.id, row_number() OVER (ORDER BY ts_rank_cd(e.tsv, q.tq) DESC) AS r
    FROM elegiveis e, q WHERE e.tsv @@ q.tq
    ORDER BY ts_rank_cd(e.tsv, q.tq) DESC LIMIT :n
)
SELECT e.doc_id, e.nome, e.pagina, e.texto, e.embedding <=> CAST(:v AS vector) AS dist
FROM elegiveis e LEFT JOIN vet ON vet.id = e.id LEFT JOIN pal ON pal.id = e.id
WHERE vet.id IS NOT NULL OR pal.id IS NOT NULL
ORDER BY COALESCE(1.0 / (60 + vet.r), 0) + COALESCE(1.0 / (60 + pal.r), 0) DESC, dist
LIMIT :k
"""

_BUSCA_VETORIAL = """
SELECT d.id AS doc_id, d.nome, t.pagina, t.texto, t.embedding <=> CAST(:v AS vector) AS dist
FROM documento_trecho t JOIN documento d ON d.id = t.documento_id AND d.versao = t.versao
WHERE d.status IN ('INDEXADO', 'INDEXANDO') AND d.embedding_model = :modelo
ORDER BY t.embedding <=> CAST(:v AS vector) LIMIT :k
"""


def buscar(
    conn: Connection, vetor: list[float], pergunta: str | None = None, k: int | None = None
) -> list[Achado]:
    """Trechos da versão vigente de documentos servíveis.

    Com `pergunta`, a busca é híbrida: une os mais próximos por vetor (cosseno) e os que contêm
    as palavras da pergunta (texto em português), fundidos por posição (RRF). Isso recupera
    artigos e números que o vetor sozinho deixa de fora. `dist` é sempre a distância vetorial.
    """
    k = k or rag_settings.rag_top_k
    params = {"v": vetor_sql(vetor), "k": k, "modelo": ai_settings.embed_model}
    if pergunta and pergunta.strip():
        sql = _BUSCA_HIBRIDA
        params |= {"q": pergunta, "n": k * 2}
    else:
        sql = _BUSCA_VETORIAL
    return [
        Achado(r.doc_id, r.nome, r.pagina, r.texto, float(r.dist))
        for r in conn.execute(text(sql), params)
    ]
