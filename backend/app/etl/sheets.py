"""Download de abas de uma planilha pública do Google Sheets como CSV.

Só o ID da planilha e o gid vêm de configuração (nunca da requisição), e ambos são validados;
o host é fixo. A planilha precisa estar como "qualquer pessoa com o link pode ver".
"""
import re

import httpx

HOST = "https://docs.google.com"
_ID = re.compile(r"^[A-Za-z0-9_-]{20,100}$")
_GID = re.compile(r"^\d{1,12}$")


class ErroFonte(RuntimeError):
    """Falha ao obter os dados da planilha (rede, permissão ou formato)."""


def baixar_aba(sheet_id: str, gid: str, limite_bytes: int,
               client: httpx.Client | None = None) -> bytes:
    if not _ID.match(sheet_id) or not _GID.match(gid):
        raise ErroFonte("configuração da planilha inválida (ID ou gid)")
    url = f"{HOST}/spreadsheets/d/{sheet_id}/export"
    own = client is None
    client = client or httpx.Client(timeout=20.0, follow_redirects=True)
    try:
        with client.stream("GET", url, params={"format": "csv", "gid": gid}) as r:
            if r.status_code in (401, 403, 404):
                raise ErroFonte("planilha inacessível: confira o ID e o compartilhamento público")
            if r.status_code != 200:
                raise ErroFonte(f"Google Sheets respondeu {r.status_code}")
            tipo = r.headers.get("content-type", "")
            if not tipo.startswith("text/csv"):
                # planilha privada devolve a página de login (HTML), não o CSV
                raise ErroFonte("a planilha não está pública (resposta não é CSV)")
            partes, total = [], 0
            for pedaco in r.iter_bytes():
                total += len(pedaco)
                if total > limite_bytes:
                    raise ErroFonte("aba maior que o limite permitido")
                partes.append(pedaco)
            return b"".join(partes)
    except httpx.HTTPError as exc:
        raise ErroFonte("não foi possível acessar o Google Sheets") from exc
    finally:
        if own:
            client.close()
