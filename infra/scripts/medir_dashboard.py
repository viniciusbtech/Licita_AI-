"""Mede a latência das rotas do dashboard contra a meta de 2 s (T130). Só a biblioteca padrão.

    python infra/scripts/medir_dashboard.py --base http://localhost:8000 --repeticoes 20

Rode com LIMITE_ATIVO=false (ou com limites altos) na API medida.
"""

import argparse
import statistics
import time
import urllib.request

# O que a tela de processos pede ao abrir, mais um filtro por texto e a exportação.
ROTAS = [
    "/filtros",
    "/kpis",
    "/graficos/distribuicao?por=modalidade",
    "/graficos/distribuicao?por=situacao",
    "/graficos/distribuicao?por=tipo",
    "/graficos/evolucao-mensal",
    "/graficos/etapas",
    "/processos?tamanho=20",
    "/processos?busca=software&tamanho=20",
    "/processos/exportar.csv",
]
META_S = 2.0


def medir(url: str) -> float:
    inicio = time.perf_counter()
    with urllib.request.urlopen(url, timeout=60) as resposta:
        resposta.read()
    return (time.perf_counter() - inicio) * 1000


def p95(valores: list[float]) -> float:
    ordenados = sorted(valores)
    return ordenados[min(len(ordenados) - 1, round(0.95 * len(ordenados)) - 1)]


def main() -> int:
    opcoes = argparse.ArgumentParser(description=__doc__)
    opcoes.add_argument("--base", default="http://localhost:8000")
    opcoes.add_argument("--repeticoes", type=int, default=20)
    args = opcoes.parse_args()
    estourou = False
    print("| rota | mediana (ms) | p95 (ms) |\n|---|---|---|")
    for rota in ROTAS:
        medir(args.base + rota)  # aquecimento
        tempos = [medir(args.base + rota) for _ in range(args.repeticoes)]
        # a exportação é um download, não faz parte da tela
        estourou |= "exportar" not in rota and p95(tempos) > META_S * 1000
        print(f"| `{rota}` | {statistics.median(tempos):.0f} | {p95(tempos):.0f} |")
    return 1 if estourou else 0


if __name__ == "__main__":
    raise SystemExit(main())
