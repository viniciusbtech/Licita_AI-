from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import Connection

from app.auth import admin_atual, autenticar, criar_token
from app.db import get_conn

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(dados: LoginIn, conn: Connection = Depends(get_conn)) -> dict:
    uid = autenticar(conn, dados.email, dados.password)
    if uid is None:
        raise HTTPException(401, "e-mail ou senha inválidos")
    token, expira = criar_token(uid)
    return {"access_token": token, "token_type": "bearer", "expires_in": expira}


@router.get("/me")
def me(admin: dict = Depends(admin_atual)) -> dict:
    return {"email": admin["email"], "role": admin["role"]}
