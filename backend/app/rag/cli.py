"""Indexa os PDFs autorizados da pasta data/documents: `python -m app.rag.cli [pasta]`."""

import json
import sys
from pathlib import Path

from app.rag import ingestao
from app.rag.ingestao import ArquivoRecusado, ConflitoDocumento


def main(pasta: Path) -> int:
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    falhas = 0
    for item in manifesto["documentos"]:
        if not item.get("publico"):
            print(f"- pulado (não autorizado para a demonstração): {item['arquivo']}")
            continue
        caminho = pasta / item["arquivo"]
        if not caminho.is_file():
            print(f"- ausente: {item['arquivo']}")
            falhas += 1
            continue
        conteudo = caminho.read_bytes()
        try:
            reg = ingestao.registrar(ingestao.nome_valido(caminho.name), conteudo, None)
        except (ArquivoRecusado, ConflitoDocumento) as exc:
            print(f"- recusado: {item['arquivo']}: {exc}")
            falhas += 1
            continue
        if reg.precisa_processar:
            ingestao.processar(reg.id, conteudo)
        with ingestao.abrir_transacao() as conn:
            from app.rag import repositorio

            d = repositorio.obter(conn, reg.id)
        print(f"- {item['arquivo']}: {reg.acao} → {d['status']} ({d['trechos']} trechos)")
        falhas += d["status"] not in ("INDEXADO", "SEM_TEXTO")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "data/documents")))
