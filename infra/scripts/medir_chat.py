"""Mede a latência do chat contra a meta de 5–8 s (T131). Só a biblioteca padrão.

    python infra/scripts/medir_chat.py --base http://localhost:8000

Chama o provedor real e gasta cota: 16 perguntas de dados (1 chamada ao modelo cada) e
8 documentais (2 chamadas e 1 embedding cada). A pausa entre elas respeita o limite de
10 perguntas por minuto por IP (o limite diário é 50).
"""

import argparse
import json
import statistics
import time
import urllib.error
import urllib.request
from pathlib import Path

EVALS = Path(__file__).resolve().parents[2] / "backend" / "app" / "ai" / "evals"
META_S = 8.0


def perguntas() -> list[tuple[str, str]]:
    def ler(nome: str) -> list[dict]:
        return json.loads((EVALS / nome).read_text(encoding="utf-8"))

    dados = [p["pergunta"] for p in ler("perguntas.json") if p["status"] == "ok"][:16]
    docs = [p["pergunta"] for p in ler("perguntas_rag.json") if p["categoria"] == "documental"]
    return [("dados", p) for p in dados] + [("documentos", p) for p in docs[:8]]


def perguntar(base: str, pergunta: str) -> tuple[str, float]:
    """Devolve (status da resposta ou "HTTP nnn", segundos até a resposta completa)."""
    pedido = urllib.request.Request(
        base + "/chat",
        data=json.dumps({"pergunta": pergunta}).encode(),
        headers={"Content-Type": "application/json"},
    )
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(pedido, timeout=90) as resposta:
            status = json.load(resposta)["status"]
    except urllib.error.HTTPError as erro:
        status = f"HTTP {erro.code}"
    except OSError as erro:
        status = type(erro).__name__
    return status, time.perf_counter() - inicio


def resumo(nome: str, medidas: list[tuple[str, float]]) -> str:
    # Falhas ficam fora dos percentis e são contadas à parte.
    tempos = sorted(s for status, s in medidas if status[0].islower())
    falhas = len(medidas) - len(tempos)
    if not tempos:
        return f"| {nome} | 0 | — | — | — | — | {falhas} |"
    p95 = tempos[max(0, round(0.95 * len(tempos)) - 1)]
    na_meta = sum(s <= META_S for s in tempos)
    return (
        f"| {nome} | {len(tempos)} | {statistics.median(tempos):.1f} | {p95:.1f} "
        f"| {tempos[-1]:.1f} | {na_meta}/{len(tempos)} | {falhas} |"
    )


def main() -> int:
    opcoes = argparse.ArgumentParser(description=__doc__)
    opcoes.add_argument("--base", default="http://localhost:8000")
    opcoes.add_argument("--pausa", type=float, default=7.0)
    args = opcoes.parse_args()

    medidas: dict[str, list[tuple[str, float]]] = {}
    for numero, (tipo, pergunta) in enumerate(perguntas()):
        if numero:
            time.sleep(args.pausa)
        status, segundos = perguntar(args.base, pergunta)
        medidas.setdefault(tipo, []).append((status, segundos))
        print(f"{tipo:10} {segundos:6.1f} s  {status:14} {pergunta}", flush=True)
        if status == "HTTP 429":
            print("Limite atingido; medição interrompida.")
            break

    print("\n| tipo | respostas | mediana (s) | p95 (s) | máx (s) | até 8 s | falhas |")
    print("|---|---|---|---|---|---|---|")
    for nome, lista in medidas.items():
        print(resumo(nome, lista))
    todas = [m for lista in medidas.values() for m in lista]
    print(resumo("total", todas))
    estourou = any(not status[0].islower() or s > META_S for status, s in todas)
    return 1 if estourou else 0


if __name__ == "__main__":
    raise SystemExit(main())
