import importlib
import pkgutil

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app import routers
from app.config import settings
from app.db import engine
from app.errors import registrar
from app.limite import LimiteRequisicoes
from app.observabilidade import RegistroRequisicoes, configurar

configurar(settings.log_nivel)

app = FastAPI(title="Licita_AI API", version="0.1.0")

# Adicionado antes do CORS para ficar por dentro dele: o 429 também leva os cabeçalhos CORS.
app.add_middleware(LimiteRequisicoes)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Accept-Language"],
)
# O último adicionado fica por fora: mede e registra inclusive o 429 e o preflight.
app.add_middleware(RegistroRequisicoes)

registrar(app)

# Registro automático: todo módulo em app/routers com um objeto `router` é incluído.
# Assim, cada agente cria o seu arquivo sem editar este.
for _mod in pkgutil.iter_modules(routers.__path__):
    _router = getattr(importlib.import_module(f"app.routers.{_mod.name}"), "router", None)
    if _router is not None:
        app.include_router(_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db() -> dict[str, str]:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail="banco indisponível") from exc
    return {"status": "ok", "database": "ok"}
