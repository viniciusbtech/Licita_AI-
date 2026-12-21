"""Autenticação do Administrador: hash de senha, JWT e dependência de proteção."""
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Connection, text

from app.config import settings
from app.db import get_conn

_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash("senha-ficticia-para-tempo-constante")
_bearer = HTTPBearer(auto_error=False)
ALGORITMO = "HS256"


def hash_senha(senha: str) -> str:
    return _hasher.hash(senha)


def verificar_senha(senha: str, hash_: str) -> bool:
    try:
        return _hasher.verify(hash_, senha)
    except (VerifyMismatchError, InvalidHashError):
        return False


def criar_token(usuario_id: int) -> tuple[str, int]:
    if len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET ausente ou curto demais (mínimo 32 caracteres)")
    expira = timedelta(minutes=settings.jwt_expire_minutes)
    agora = datetime.now(UTC)
    token = jwt.encode(
        {"sub": str(usuario_id), "iat": agora, "exp": agora + expira},
        settings.jwt_secret,
        algorithm=ALGORITMO,
    )
    return token, int(expira.total_seconds())


def autenticar(conn: Connection, email: str, senha: str) -> int | None:
    """Retorna o id do usuário ou None. Gasta o mesmo tempo se o e-mail não existe."""
    row = conn.execute(
        text("SELECT id, senha_hash FROM usuario WHERE lower(email)=lower(:e) AND ativo"),
        {"e": email.strip()},
    ).first()
    if row is None:
        verificar_senha(senha, _DUMMY_HASH)
        return None
    return row.id if verificar_senha(senha, row.senha_hash) else None


def admin_atual(
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
    conn: Connection = Depends(get_conn),
) -> dict:
    nao_autorizado = HTTPException(401, "não autenticado", headers={"WWW-Authenticate": "Bearer"})
    if cred is None or len(settings.jwt_secret) < 32:
        raise nao_autorizado
    try:
        dados = jwt.decode(
            cred.credentials, settings.jwt_secret, algorithms=[ALGORITMO],
            options={"require": ["exp", "sub"]},
        )
        uid = int(dados["sub"])
    except (jwt.PyJWTError, ValueError) as exc:
        raise nao_autorizado from exc
    user = conn.execute(
        text("SELECT id, email, perfil FROM usuario WHERE id=:i AND ativo"), {"i": uid}
    ).first()
    if user is None:
        raise nao_autorizado
    if user.perfil != "ADMIN":
        raise HTTPException(403, "sem permissão")
    return {"id": user.id, "email": user.email, "role": user.perfil}
