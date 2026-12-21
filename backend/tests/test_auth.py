from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import Connection

from app.auth import ALGORITMO, admin_atual, autenticar, criar_token, hash_senha, verificar_senha
from app.config import settings


@pytest.fixture(autouse=True)
def jwt_config(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "segredo-exclusivo-dos-testes-unitarios-123")
    monkeypatch.setattr(settings, "jwt_expire_minutes", 10)


@pytest.fixture(scope="module")
def senha_hash():
    return hash_senha("senha-correta")


@pytest.fixture()
def conn():
    return Mock(spec=Connection)


def credencial(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_hash_e_verificacao(senha_hash):
    assert senha_hash.startswith("$argon2")
    assert verificar_senha("senha-correta", senha_hash)
    assert not verificar_senha("senha-errada", senha_hash)
    assert not verificar_senha("senha-correta", "hash-invalido")


@pytest.mark.parametrize("email,senha,esperado", [
    (" Admin@teste.local ", "senha-correta", 7),
    ("admin@teste.local", "senha-errada", None),
])
def test_autenticar_usuario(conn, senha_hash, email, senha, esperado):
    conn.execute.return_value.first.return_value = SimpleNamespace(id=7, senha_hash=senha_hash)
    assert autenticar(conn, email, senha) == esperado
    sql, parametros = conn.execute.call_args.args
    assert "lower(email)=lower(:e) AND ativo" in str(sql)
    assert parametros == {"e": email.strip()}


def test_autenticar_usuario_ausente(conn):
    conn.execute.return_value.first.return_value = None
    assert autenticar(conn, "ausente@teste.local", "senha-correta") is None


def test_token_assinado_e_prazo():
    token, segundos = criar_token(7)
    dados = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITMO])
    assert dados["sub"] == "7"
    assert dados["exp"] - dados["iat"] == segundos == 600


def test_segredo_curto_impede_emissao_e_autorizacao(conn, monkeypatch):
    token, _ = criar_token(7)
    monkeypatch.setattr(settings, "jwt_secret", "curto")
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        criar_token(7)
    with pytest.raises(HTTPException) as exc:
        admin_atual(credencial(token), conn)
    assert exc.value.status_code == 401
    conn.execute.assert_not_called()


@pytest.mark.parametrize("caso", [
    "ausente", "malformado", "assinatura-incorreta", "expirado", "sem-exp", "sem-sub",
    "sub-invalido", "sem-assinatura",
])
def test_credencial_invalida_nao_consulta_banco(conn, caso):
    dados = {"sub": "7", "exp": datetime.now(UTC) + timedelta(minutes=10)}
    segredo = settings.jwt_secret
    algoritmo = ALGORITMO
    if caso == "expirado":
        dados["exp"] = datetime.now(UTC) - timedelta(minutes=1)
    elif caso == "sem-exp":
        del dados["exp"]
    elif caso == "sem-sub":
        del dados["sub"]
    elif caso == "sub-invalido":
        dados["sub"] = "abc"
    elif caso == "assinatura-incorreta":
        segredo = "outro-segredo-exclusivo-de-testes-123456"
    elif caso == "sem-assinatura":
        algoritmo, segredo = "none", ""

    token = jwt.encode(dados, segredo, algorithm=algoritmo)
    if caso == "malformado":
        token = "invalido"
    cred = None if caso == "ausente" else credencial(token)
    with pytest.raises(HTTPException) as exc:
        admin_atual(cred, conn)
    assert exc.value.status_code == 401
    assert exc.value.headers == {"WWW-Authenticate": "Bearer"}
    conn.execute.assert_not_called()


@pytest.mark.parametrize("perfil,esperado", [(None, 401), ("LEITOR", 403)])
def test_usuario_sem_permissao(conn, perfil, esperado):
    usuario = None if perfil is None else SimpleNamespace(id=7, perfil=perfil)
    conn.execute.return_value.first.return_value = usuario
    token, _ = criar_token(7)
    with pytest.raises(HTTPException) as exc:
        admin_atual(credencial(token), conn)
    assert exc.value.status_code == esperado


def test_admin_ativo_autorizado(conn):
    conn.execute.return_value.first.return_value = SimpleNamespace(
        id=7, email="admin@teste.local", perfil="ADMIN",
    )
    token, _ = criar_token(7)
    assert admin_atual(credencial(token), conn) == {
        "id": 7, "email": "admin@teste.local", "role": "ADMIN",
    }
    sql, parametros = conn.execute.call_args.args
    assert "WHERE id=:i AND ativo" in str(sql)
    assert parametros == {"i": 7}
