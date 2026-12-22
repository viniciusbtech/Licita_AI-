"""Limite de requisições por IP (T126)."""

import pytest
from fastapi.testclient import TestClient

from app.ai.llm import get_llm
from app.config import settings
from app.db import get_conn
from app.limite import Limitador, _cliente, _regras, limitador
from app.main import app


class Relogio:
    agora = 1000.0

    def __call__(self):
        return self.agora


def test_janela_deslizante_e_espera():
    relogio = Relogio()
    lim = Limitador(relogio)
    regras = [(2, 60)]
    assert lim.registrar("chat", "a", regras) == 0
    relogio.agora += 10
    assert lim.registrar("chat", "a", regras) == 0
    assert lim.registrar("chat", "a", regras) == 50
    assert lim.registrar("chat", "b", regras) == 0  # outro cliente não é afetado
    relogio.agora += 50
    assert lim.registrar("chat", "a", regras) == 0  # pedidos recusados não contaram


def test_regra_diaria_vale_junto_com_a_por_minuto():
    relogio = Relogio()
    lim = Limitador(relogio)
    regras = [(10, 60), (3, 86_400)]
    for _ in range(3):
        assert lim.registrar("chat", "a", regras) == 0
        relogio.agora += 120
    assert lim.registrar("chat", "a", regras) == 86_400 - 360


def test_limite_zero_bloqueia_tudo():
    assert Limitador(Relogio()).registrar("chat", "a", [(0, 60)]) == 60


@pytest.mark.parametrize("metodo,caminho,nome", [
    ("POST", "/chat", "chat"), ("POST", "/chat/", "chat"), ("POST", "/chat/documentos", "chat"),
    ("POST", "/auth/login", "login"), ("GET", "/processos/exportar.csv", "exportar"),
    ("GET", "/kpis", "geral"),
])
def test_contador_por_rota(metodo, caminho, nome):
    assert _regras(metodo, caminho, settings)[0] == nome


def test_ipv6_agrupado_por_64():
    a = _cliente({"client": ("2001:db8:1:2::1", 0)})
    assert a == _cliente({"client": ("2001:db8:1:2:ffff::9", 0)})
    assert a != _cliente({"client": ("2001:db8:1:3::1", 0)})
    assert _cliente({"client": None}) == "desconhecido"


def test_ip_vem_do_cabecalho_configurado():
    def scope(valor):
        cabecalhos = [(b"cf-connecting-ip", valor), (b"x-forwarded-for", b"198.51.100.1")]
        return {"client": ("10.0.0.1", 0), "headers": cabecalhos}

    assert _cliente(scope(b"203.0.113.9"), "cf-connecting-ip") == "203.0.113.9"
    assert _cliente(scope(b"nao-e-ip"), "cf-connecting-ip") == "10.0.0.1"
    assert _cliente(scope(b"203.0.113.9")) == "10.0.0.1"  # sem configurar, o cabeçalho é ignorado


@pytest.fixture()
def http(monkeypatch):
    monkeypatch.setattr(settings, "limite_ativo", True)
    monkeypatch.setattr(settings, "limite_chat_min", 2)
    limitador.limpar()
    # Sem chave de IA nem banco: o que se testa é o limite, não o chat.
    app.dependency_overrides[get_llm] = lambda: None
    app.dependency_overrides[get_conn] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_chat_responde_429_no_formato_padrao_com_cors(http):
    origem = {"Origin": "http://localhost:3000"}
    # corpo inválido (422): conta para o limite sem chamar modelo nem banco
    for caminho in ("/chat", "/chat/documentos"):
        assert http.post(caminho, json={}, headers=origem).status_code == 422
    r = http.post("/chat", json={}, headers=origem | {"X-Forwarded-For": "203.0.113.9"})
    assert r.status_code == 429
    assert r.json()["codigo"] == "limite_excedido"
    assert int(r.headers["Retry-After"]) >= 1
    assert r.headers["access-control-allow-origin"] == origem["Origin"]


def test_health_e_preflight_nao_contam(http, monkeypatch):
    monkeypatch.setattr(settings, "limite_geral_min", 0)
    assert http.get("/health").status_code == 200
    pre = {"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"}
    assert http.options("/chat", headers=pre).status_code == 200
    assert http.get("/rota-inexistente").status_code == 429


def test_pode_ser_desligado(http, monkeypatch):
    monkeypatch.setattr(settings, "limite_ativo", False)
    for _ in range(4):
        assert http.post("/chat", json={}).status_code == 422
