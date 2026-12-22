"""Indexa os PDFs autorizados da pasta data/documents: `python -m app.rag.cli [pasta]`."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import httpx

from app.ai.config import ai_settings
from app.ai.embeddings import LOTE_CLOUDFLARE, embed
from app.rag import ingestao
from app.rag.ingestao import ArquivoRecusado, ConflitoDocumento


def embedder_com_cache(pasta: Path, http: httpx.Client) -> ingestao.Embedder:
    """Guarda lotes concluídos para retomar uma ingestão interrompida sem gastar cota outra vez."""
    pasta.mkdir(parents=True, exist_ok=True)

    def gerar(textos: list[str]) -> list[list[float]]:
        vetores = []
        for i in range(0, len(textos), LOTE_CLOUDFLARE):
            lote = textos[i:i + LOTE_CLOUDFLARE]
            chave = json.dumps([ai_settings.embed_model, ai_settings.embed_dim, lote],
                               ensure_ascii=False).encode("utf-8")
            arquivo = pasta / (hashlib.sha256(chave).hexdigest() + ".json")
            if arquivo.exists():
                novos = json.loads(arquivo.read_text(encoding="utf-8"))
            else:
                novos = embed(lote, http=http, limite=ingestao.orcamento_ingestao)
                temporario = arquivo.with_suffix(".tmp")
                temporario.write_text(json.dumps(novos), encoding="utf-8")
                temporario.replace(arquivo)
            vetores.extend(novos)
            if len(vetores) % 256 == 0 or len(vetores) == len(textos):
                print(f"  Embeddings: {len(vetores)}/{len(textos)}; "
                      f"{ingestao.orcamento_ingestao.tokens} tokens nesta execução", flush=True)
        return vetores

    return gerar


def main(pasta: Path, embedder: ingestao.Embedder | None = None) -> int:
    if ai_settings.embed_model.startswith("@cf/") and not (
        ai_settings.cloudflare_account_id and ai_settings.cloudflare_api_token.get_secret_value()
    ):
        print("Configure CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN antes da indexação.")
        return 1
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
            ingestao.processar(reg.id, conteudo, embedder)
        with ingestao.abrir_transacao() as conn:
            from app.rag import repositorio

            d = repositorio.obter(conn, reg.id)
        print(f"- {item['arquivo']}: {reg.acao} -> {d['status']} ({d['trechos']} trechos, "
              f"modelo: {d['embedding_model']})", flush=True)
        ok = d["status"] == "SEM_TEXTO" or (
            d["status"] == "INDEXADO" and d["embedding_model"] == ai_settings.embed_model
        )
        falhas += not ok
        if not ok and d["mensagem"]:
            print(f"  {d['mensagem']}; interrompendo para evitar novas chamadas ao provedor.")
            break
    print(f"Uso nesta execução: {ingestao.orcamento_ingestao.chamadas} lotes, "
          f"{ingestao.orcamento_ingestao.tokens} tokens contabilizados.")
    return 1 if falhas else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path, nargs="?", default=Path("data/documents"))
    parser.add_argument("--cache-dir", type=Path, help="salva lotes de embeddings da Cloudflare")
    args = parser.parse_args()
    with httpx.Client() as http:
        cache = (embedder_com_cache(args.cache_dir, http)
                 if args.cache_dir and ai_settings.embed_model.startswith("@cf/") else None)
        sys.exit(main(args.pasta, cache))
