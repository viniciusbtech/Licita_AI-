"""Uso: python -m app.ai.evals.avaliar [--real] [--saida arquivo.md]

Sem --real, o "modelo" devolve o SQL de referência: mede validador, banco e respostas, não a IA.
Com --real, chama o provedor configurado (consome cota) e mede precisão, latência e tokens.
Requer o dataset sintético (data/mock) carregado, com data_base = 2026-12-01.
"""

import argparse
import json
import statistics
import time
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.ai.llm import LLM, GeminiLLM, LLMIndisponivel, Orcamento, RespostaLLM
from app.ai.servico import RespostaChat, responder

PERGUNTAS = json.loads((Path(__file__).parent / "perguntas.json").read_text(encoding="utf-8"))
DATA_BASE = date(2026, 12, 1)


class LLMReferencia:
    def __init__(self, caso: dict) -> None:
        self.caso = caso

    def gerar_json(self, sistema: str, pergunta: str, esquema: dict) -> RespostaLLM:
        sql = self.caso.get("sql_referencia")
        tipo = "sql" if sql else self.caso["status"]
        return RespostaLLM({"tipo": tipo, "sql": sql, "titulo": "Resultado"})


def _norm(valor):
    try:
        return Decimal(str(valor)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return str(valor)


def correta(caso: dict, resposta: RespostaChat) -> bool:
    """Mesmo status e, se houver dados, os mesmos valores (colunas extras são toleradas)."""
    if resposta.status != caso["status"]:
        return False
    if resposta.status != "ok":
        return True
    obtidas = [[_norm(v) for v in linha] for linha in resposta.tabela.linhas]
    esperadas = [[_norm(v) for v in linha] for linha in caso["esperado"]]
    if len(obtidas) != len(esperadas):
        return False
    contem = lambda linha, alvo: all(v in linha for v in alvo)  # noqa: E731
    if caso["ordenado"]:
        return all(contem(o, e) for o, e in zip(obtidas, esperadas, strict=True))
    for alvo in esperadas:
        for i, linha in enumerate(obtidas):
            if contem(linha, alvo):
                del obtidas[i]
                break
        else:
            return False
    return True


def rodar(criar_llm, pausa_s: float = 0) -> list[dict]:
    linhas = []
    for caso in PERGUNTAS:
        llm: LLM = criar_llm(caso)
        inicio = time.monotonic()
        try:
            r = responder(caso["pergunta"], llm, referencia=DATA_BASE)
            status, ok = r.status, correta(caso, r)
            sql = r.auditoria.sql if r.auditoria else ""
            tokens = (
                (r.auditoria.tokens_entrada, r.auditoria.tokens_saida) if r.auditoria else (0, 0)
            )
        except LLMIndisponivel as exc:
            status, ok, sql, tokens = f"erro: {exc}", False, "", (0, 0)
        ms = int((time.monotonic() - inicio) * 1000)
        linhas.append(
            dict(id=caso["id"], categoria=caso["categoria"], esperado=caso["status"],
                 status=status, ok=ok, ms=ms, entrada=tokens[0], saida=tokens[1], sql=sql)
        )  # fmt: skip
        time.sleep(pausa_s)
    return linhas


class _Contador:
    """Conta tokens também das recusas, que não têm metadados de auditoria."""

    def __init__(self) -> None:
        self.llm = GeminiLLM(limite=Orcamento(10_000, 10_000_000))
        self.entrada = self.saida = 0

    def gerar_json(self, sistema: str, pergunta: str, esquema: dict) -> RespostaLLM:
        r = self.llm.gerar_json(sistema, pergunta, esquema)
        self.entrada += r.tokens_entrada
        self.saida += r.tokens_saida
        return r


def relatorio(linhas: list[dict], modo: str, tokens: tuple[int, int] | None) -> str:
    acertos = sum(x["ok"] for x in linhas)
    tempos = sorted(x["ms"] for x in linhas)
    p95 = tempos[max(0, round(0.95 * len(tempos)) - 1)]
    texto = [
        f"# Avaliação do Text-to-SQL — {modo}",
        "",
        f"- Data: {date.today().isoformat()} · data-base dos dados: {DATA_BASE.isoformat()}",
        f"- Corretas: **{acertos}/{len(linhas)}** ({100 * acertos / len(linhas):.0f}%)",
        f"- Latência total por pergunta: mediana {statistics.median(tempos):.0f} ms, p95 {p95} ms",
    ]
    if tokens:
        texto.append(f"- Tokens: {tokens[0]} de entrada, {tokens[1]} de saída")
    texto += ["", "| id | categoria | esperado | obtido | ok | ms |", "|---|---|---|---|---|---|"]
    texto += [
        f"| {x['id']} | {x['categoria']} | {x['esperado']} | {x['status']} | "
        f"{'sim' if x['ok'] else '**não**'} | {x['ms']} |"
        for x in linhas
    ]
    falhas = [x for x in linhas if not x["ok"]]
    if falhas:
        texto += ["", "## Falhas", ""]
        texto += [f"- `{x['id']}` ({x['status']}): `{x['sql']}`" for x in falhas]
    return "\n".join(texto) + "\n"


def main() -> int:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--real", action="store_true")
    args.add_argument("--saida")
    args.add_argument("--pausa", type=float, default=6, help="segundos entre chamadas reais")
    opcoes = args.parse_args()
    if opcoes.real:
        contador = _Contador()
        linhas = rodar(lambda _: contador, opcoes.pausa)
        texto = relatorio(linhas, contador.llm.cfg.llm_model, (contador.entrada, contador.saida))
    else:
        linhas = rodar(LLMReferencia)
        texto = relatorio(linhas, "SQL de referência (sem IA)", None)
    print(texto)
    if opcoes.saida:
        Path(opcoes.saida).write_text(texto, encoding="utf-8")
    return 0 if all(x["ok"] for x in linhas) else 1


if __name__ == "__main__":
    raise SystemExit(main())
