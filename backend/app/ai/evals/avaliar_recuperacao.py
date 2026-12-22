"""Compara embeddings em amostra fixa e mede o limiar na base indexada.

Uso: python -m app.ai.evals.avaliar_recuperacao amostra --pasta ../data/documents
     python -m app.ai.evals.avaliar_recuperacao calibrar
"""

import argparse
import json
import math
import random
import statistics
import time
from pathlib import Path

from sqlalchemy import text

from app.ai.config import ai_settings
from app.ai.embeddings import embed
from app.ai.evals.avaliar_rag import PERGUNTAS
from app.ai.llm import LimiteExcedido, LLMIndisponivel, Orcamento
from app.db import engine
from app.rag import repositorio
from app.rag.chunks import dividir
from app.rag.extracao import extrair

CASOS = [p for p in PERGUNTAS if p["categoria"] in ("documental", "sem_evidencia")]


def fontes(caso: dict, amostra_original: bool = False) -> set[tuple[str, int]]:
    fontes_caso = caso.get("fontes", [])
    if amostra_original:
        # Preserva a mesma amostra e gabarito da comparação de 22/12/2026.
        fontes_caso = [f for f in fontes_caso
                       if f["documento"] in {"L14133.pdf", "INEXIGIBILIDADEart74Ipdf.pdf"}]
    return {(f["documento"], p) for f in fontes_caso for p in f["paginas"]}


def amostra(pasta: Path) -> list[tuple[str, int, str]]:
    corpus = []
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    for item in manifesto["documentos"]:
        if item["publico"]:
            nome = item["arquivo"]
            trechos = dividir(extrair((pasta / nome).read_bytes()))
            corpus.extend((nome, t.pagina, t.texto) for t in trechos)
    return selecionar(corpus)


def selecionar(corpus: list[tuple[str, int, str]]) -> list[tuple[str, int, str]]:
    esperadas = set().union(*(fontes(p, amostra_original=True) for p in CASOS))
    positivos = [t for t in corpus if t[:2] in esperadas]
    outros = [t for t in corpus if t[:2] not in esperadas]
    # Os dois modelos recebem os mesmos textos e as 11 mesmas perguntas.
    # Limite de 80 textos no Gemini, abaixo dos 100/min observados.
    if len(positivos) + len(CASOS) > 80:
        raise ValueError("amostra de páginas esperadas ultrapassa o orçamento de comparação")
    rng = random.Random(42)
    return positivos + rng.sample(outros, 80 - len(CASOS) - len(positivos))


def distancia(a: list[float], b: list[float]) -> float:
    return 1 - sum(x * y for x, y in zip(a, b, strict=True)) / (math.hypot(*a) * math.hypot(*b))


def pontuar(trechos, docs, consultas) -> dict:
    linhas = []
    for caso, consulta in zip(CASOS, consultas, strict=True):
        ordem = sorted((distancia(v, consulta), i) for i, v in enumerate(docs))
        rank = next((r for r, (_, i) in enumerate(ordem, 1)
                     if trechos[i][:2] in fontes(caso, amostra_original=True)), None)
        linhas.append({"id": caso["id"], "distancia": round(ordem[0][0], 4), "rank": rank})
    positivos = [x for x in linhas if x["id"].startswith("d")]
    return {"trechos": len(trechos), "perguntas": len(CASOS),
            "recall@8": sum(x["rank"] is not None and x["rank"] <= 8
                            for x in positivos) / len(positivos),
            "mrr": statistics.mean(1 / x["rank"] if x["rank"] else 0 for x in positivos),
            "casos": linhas}


def comparar(pasta: Path, modelos: list[str]) -> list[dict]:
    trechos = amostra(pasta)
    resultados = []
    for modelo in modelos:
        cfg = ai_settings.model_copy(update={"embed_model": modelo})
        limite = Orcamento(10, 100_000)
        inicio = time.monotonic()
        try:
            docs = embed([t[2] for t in trechos], cfg=cfg, limite=limite)
            consultas = embed([p["pergunta"] for p in CASOS], cfg=cfg,
                              limite=limite, consulta=True)
        except (LLMIndisponivel, LimiteExcedido) as exc:
            resultados.append({"modelo": modelo, "erro": str(exc)})
            continue
        resultados.append({"modelo": modelo, **pontuar(trechos, docs, consultas),
                           "tokens_reportados": limite.tokens,
                           "segundos": round(time.monotonic() - inicio, 2)})
    return resultados


def comparar_indexados(pasta: Path) -> dict:
    """Reaproveita os vetores da base na mesma amostra, gerando somente as consultas."""
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    corpus = []
    with engine.connect() as conn:
        for item in manifesto["documentos"]:
            if not item["publico"]:
                continue
            linhas = conn.execute(text("""
                SELECT d.nome, t.pagina, t.texto FROM documento_trecho t
                JOIN documento d ON d.id = t.documento_id AND d.versao = t.versao
                WHERE d.nome = :nome AND d.embedding_model = :modelo AND d.status = 'INDEXADO'
                ORDER BY t.ordem
            """), {"nome": item["arquivo"], "modelo": ai_settings.embed_model}).all()
            if not linhas:
                raise ValueError(f"documento ainda não indexado: {item['arquivo']}")
            corpus.extend(tuple(linha) for linha in linhas)
        amostra_db = selecionar(corpus)
        docs = [json.loads(conn.execute(text("""
            SELECT t.embedding::text FROM documento_trecho t
            JOIN documento d ON d.id = t.documento_id AND d.versao = t.versao
            WHERE d.nome = :nome AND t.pagina = :pagina AND t.texto = :texto
            LIMIT 1
        """), {"nome": nome, "pagina": pagina, "texto": trecho}).scalar_one())
                for nome, pagina, trecho in amostra_db]
    limite = Orcamento(5, 20_000)
    inicio = time.monotonic()
    consultas = embed([p["pergunta"] for p in CASOS], limite=limite, consulta=True)
    return {"modelo": ai_settings.embed_model, **pontuar(amostra_db, docs, consultas),
            "tokens_reportados": limite.tokens,
            "segundos_consultas": round(time.monotonic() - inicio, 2),
            "calibracao_base_integral": calibrar(consultas)}


def calibrar(vetores: list[list[float]] | None = None) -> dict:
    limite = Orcamento(5, 20_000)
    if vetores is None:
        vetores = embed([p["pergunta"] for p in CASOS], limite=limite, consulta=True)
    linhas = []
    with engine.connect() as conn:
        for caso, vetor in zip(CASOS, vetores, strict=True):
            achados = repositorio.buscar(conn, vetor, caso["pergunta"])
            melhor = min((a.distancia for a in achados), default=None)
            rank = next((r for r, a in enumerate(achados, 1)
                         if (a.documento, a.pagina) in fontes(caso)), None)
            linhas.append({"id": caso["id"], "distancia": melhor, "rank": rank})
    positivos = [x for x in linhas if x["id"].startswith("d")]
    if any(x["distancia"] is None for x in positivos):
        raise ValueError("base indexada não contém evidência recuperada")
    # Menor limiar que preserva todas as perguntas positivas, com centésimo de folga.
    limiar = math.ceil(max(x["distancia"] for x in positivos) * 100) / 100 + 0.01
    return {"modelo": ai_settings.embed_model, "limiar_sugerido": round(limiar, 2),
            "tokens_reportados": limite.tokens, "casos": linhas}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=["amostra", "calibrar", "indexados"])
    parser.add_argument("--pasta", type=Path, default=Path("data/documents"))
    parser.add_argument("--modelos", nargs="+",
                        default=["gemini-embedding-2", ai_settings.embed_model])
    args = parser.parse_args()
    if args.modo == "amostra":
        resultado = comparar(args.pasta, args.modelos)
    elif args.modo == "indexados":
        resultado = comparar_indexados(args.pasta)
    else:
        resultado = calibrar()
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
