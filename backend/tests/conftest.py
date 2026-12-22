import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.auth import hash_senha
from app.db import get_conn
from app.limite import limitador
from app.main import app

SENHA = "senha-de-teste-123"


@pytest.fixture(autouse=True)
def limite_zerado():
    """Os contadores por IP são globais: um teste não pode consumir o limite do outro."""
    limitador.limpar()


@pytest.fixture()
def client():
    """Cliente HTTP com banco isolado: tudo é desfeito (rollback) ao final do teste."""
    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.connect() as conn:
        tx = conn.begin()
        conn.execute(text("DELETE FROM processo"))
        conn.execute(
            text("INSERT INTO usuario (email, senha_hash) VALUES ('admin@teste.local', :h)"),
            {"h": hash_senha(SENHA)},
        )
        app.dependency_overrides[get_conn] = lambda: (yield conn)
        yield TestClient(app)
        app.dependency_overrides.clear()
        tx.rollback()


@pytest.fixture()
def auth(client):
    r = client.post("/auth/login", json={"email": "admin@teste.local", "password": SENHA})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
