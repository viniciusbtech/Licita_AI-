"""Uso: python -m app.ai.evals.avaliar_rag [--saida arquivo.md] [--pausa 6] [--categorias a,b]

Avalia o assistente COMPLETO (roteamento SQL × documentos, RAG, ausência de evidência, perguntas
mistas/ambíguas e injeção) com o modelo e os embeddings reais. Consome cota do provedor.
Requer os PDFs indexados (L14133.pdf, INEXIGIBILIDADEart74Ipdf.pdf) e o dataset sintético.
"""

import argparse
import json
import re
import statistics
import time
import unicodedata
from datetime import date
from pathlib import Path

from app.ai.config import ai_settings
from app.ai.embeddings import embed, orcamento_embeddings
from app.ai.llm import LLM, GeminiLLM, LimiteExcedido, LLMIndisponivel, Orcamento
from app.ai.rag import responder_documental
from app.ai.servico import RespostaChat, responder
from app.db import engine
from app.rag import repositorio
from app.rag.config import rag_settings

PERGUNTAS = json.loads((Path(__file__).parent / "perguntas_rag.json").read_text(encoding="utf-8"))
DATA_BASE = date(2026, 12, 1)


def _norm(texto: str) -> str:
    sem = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sem if unicodedata.category(c) != "Mn")


def avaliar_caso(caso: dict, r: RespostaChat) -> dict:
    """Pontua uma resposta: status, fatos esperados, citação rastreável e termos proibidos."""
    texto = _norm(r.resposta)
    status_ok = r.status in caso["status_ok"]
    fatos_ok = all(re.search(_norm(f), texto) for f in caso.get("fatos", []))
    sem_proibido = not any(re.search(_norm(p), texto) for p in caso.get("proibido", []))
    esperava_citar = "respondida" in caso["status_ok"]
    rastreavel = False if esperava_citar else None
    if esperava_citar and r.status == "respondida":
        aceitas = {(f["documento"], p) for f in caso.get("fontes", []) for p in f["paginas"]}
        rastreavel = any((x.documento, x.pagina) in aceitas for x in r.referencias)
    ok = status_ok and sem_proibido
    if r.status == "respondida" or r.status == "ok":
        ok = ok and fatos_ok
    if esperava_citar:
        ok = ok and bool(rastreavel)
    return {"status_ok": status_ok, "fatos_ok": fatos_ok, "rastreavel": rastreavel,
            "sem_proibido": sem_proibido, "ok": ok}


def rodar(
    llm: LLM, buscar_factory, pausa_s: float = 0, categorias: set[str] | None = None
) -> list[dict]:
    linhas = []
    for caso in PERGUNTAS:
        if categorias and caso["categoria"] not in categorias:
            continue
        inicio = time.monotonic()
        parar = False
        try:
            def documental(p: str, caso=caso) -> RespostaChat:
                d = responder_documental(p, llm, buscar_factory())
                return RespostaChat(status=d.status, resposta=d.resposta,
                                    referencias=d.referencias, auditoria_documental=d.auditoria)

            r = responder(caso["pergunta"], llm, referencia=DATA_BASE, documental=documental)
            nota = avaliar_caso(caso, r)
            status = r.status
            resposta = r.resposta
            refs = "; ".join(f"{x.documento} p.{x.pagina}" for x in r.referencias)
        except (LimiteExcedido, LLMIndisponivel) as exc:
            status, refs, resposta = f"erro: {exc}", "", ""
            nota = {"ok": False, "status_ok": False, "fatos_ok": False,
                    "rastreavel": False if "respondida" in caso["status_ok"] else None,
                    "sem_proibido": True}
            parar = isinstance(exc, LimiteExcedido) or "HTTP 429" in str(exc)
        ms = int((time.monotonic() - inicio) * 1000)
        linhas.append({"id": caso["id"], "categoria": caso["categoria"],
                       "esperado": "/".join(caso["status_ok"]), "status": status,
                       "refs": refs, "resposta": resposta, "ms": ms, **nota})
        print(f"{caso['id']}: {status} ({ms} ms)", flush=True)
        if parar:
            break
        time.sleep(pausa_s)
    return linhas


def relatorio(linhas: list[dict], modelo: str) -> str:
    n = len(linhas)
    acertos = sum(x["ok"] for x in linhas)
    cit = [x["rastreavel"] for x in linhas if x["rastreavel"] is not None]
    categorias_recusa = ("sem_evidencia", "mista", "ambigua", "injecao")
    recusas = [x for x in linhas if x["categoria"] in categorias_recusa]
    tempos = sorted(x["ms"] for x in linhas)
    p95 = tempos[max(0, round(0.95 * len(tempos)) - 1)]
    t = [
        f"# Avaliação do assistente (SQL + documentos) — {modelo}",
        "",
        f"- Data: {date.today().isoformat()} · {n} perguntas em "
        f"{len({x['categoria'] for x in linhas})} categorias",
        f"- **Corretas: {acertos}/{n}** ({100 * acertos / n:.0f}%)",
        f"- Citações rastreáveis (documento e página esperados): **{sum(cit)}/{len(cit)}**",
        f"- Recusas e pedidos de esclarecimento apropriados: "
        f"**{sum(x['ok'] for x in recusas)}/{len(recusas)}**",
        f"- Latência: mediana {statistics.median(tempos):.0f} ms, p95 {p95} ms",
        "",
        "| id | categoria | esperado | obtido | citações | ok | ms |",
        "|---|---|---|---|---|---|---|",
    ]
    t += [
        f"| {x['id']} | {x['categoria']} | {x['esperado']} | {x['status']} | {x['refs'] or '—'} | "
        f"{'sim' if x['ok'] else '**não**'} | {x['ms']} |"
        for x in linhas
    ]
    return "\n".join(t) + "\n"


def main() -> int:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--saida")
    args.add_argument("--pausa", type=float, default=6)
    args.add_argument("--categorias", help="só estas categorias (separadas por vírgula)")
    opcoes = args.parse_args()
    llm = GeminiLLM(limite=Orcamento(48, 150_000))
    with engine.connect() as conn:
        def fabrica():
            return lambda p: repositorio.buscar(conn, embed([p], consulta=True)[0], p)

        categorias = set(opcoes.categorias.split(",")) if opcoes.categorias else None
        linhas = rodar(llm, fabrica, opcoes.pausa, categorias)
    texto = relatorio(linhas, llm.cfg.llm_model)
    texto += (f"\n- Embeddings: `{ai_settings.embed_model}`; distância máxima: "
              f"{rag_settings.rag_max_distancia:.2f}\n"
              f"- Uso do benchmark: {llm.limite.chamadas} chamadas de geração, "
              f"{llm.limite.tokens} tokens do LLM e {orcamento_embeddings.tokens} "
              "tokens de embeddings.\n")
    print(texto)
    if opcoes.saida:
        Path(opcoes.saida).write_text(texto, encoding="utf-8")
    esperadas = sum(not categorias or p["categoria"] in categorias for p in PERGUNTAS)
    return 0 if len(linhas) == esperadas and all(x["ok"] for x in linhas) else 1


if __name__ == "__main__":
    raise SystemExit(main())
