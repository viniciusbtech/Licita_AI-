"""Cria ou atualiza o Administrador.

Uso: ADMIN_EMAIL=... ADMIN_PASSWORD=... python -m app.cli_admin
"""
import os
import sys

from sqlalchemy import text

from app.auth import hash_senha
from app.db import engine


def main() -> int:
    email = os.environ.get("ADMIN_EMAIL", "").strip()
    senha = os.environ.get("ADMIN_PASSWORD", "")
    if not email or len(senha) < 12:
        print("Defina ADMIN_EMAIL e ADMIN_PASSWORD (mínimo 12 caracteres).", file=sys.stderr)
        return 1
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO usuario (email, senha_hash) VALUES (lower(:e), :h) "
                 "ON CONFLICT (email) DO UPDATE SET senha_hash=EXCLUDED.senha_hash, ativo=true"),
            {"e": email, "h": hash_senha(senha)},
        )
    print(f"Administrador {email.lower()} pronto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
