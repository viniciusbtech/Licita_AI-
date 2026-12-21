"""Uso: python -m app.etl.cli arquivo1.csv [arquivo2.csv ...]"""
import sys
from pathlib import Path

from sqlalchemy import text

from app.config import settings
from app.db import engine


def main(caminhos: list[str]) -> int:
    from app.etl.loader import importar

    if not caminhos:
        print(__doc__)
        return 1
    with engine.begin() as conn:
        for c in caminhos:
            p = Path(c)
            r = importar(conn, p.name, p.read_bytes(), origem=p.suffix[1:].upper())
            print(f"{p.name}: lidas={r.linhas_lidas} novas={r.inseridos} "
                  f"atualizadas={r.atualizados} ignoradas={r.ignorados} erros={r.com_erro}")
        if settings.data_base:
            conn.execute(text(
                "INSERT INTO configuracao (chave, valor) VALUES ('data_base', :v) "
                "ON CONFLICT (chave) DO UPDATE SET valor = EXCLUDED.valor"),
                {"v": settings.data_base.isoformat()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
