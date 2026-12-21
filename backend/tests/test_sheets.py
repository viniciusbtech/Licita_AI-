from pathlib import Path

import httpx
import pytest

from app.config import settings
from app.etl.sheets import ErroFonte, baixar_aba
from app.routers import importacoes

ID = "a" * 44
AMOSTRA = Path(__file__).resolve().parents[2] / "data" / "sample" / "amostra_valida.csv"


def cliente(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def csv_ok(request):
    assert request.url.host == "docs.google.com"
    assert request.url.params["gid"] == "123" and request.url.params["format"] == "csv"
    return httpx.Response(200, content=b"a;b\n1;2\n", headers={"content-type": "text/csv"})


def test_baixar_aba_ok():
    assert baixar_aba(ID, "123", 1000, cliente(csv_ok)) == b"a;b\n1;2\n"


@pytest.mark.parametrize("resposta,msg", [
    (httpx.Response(200, content=b"<html>login</html>", headers={"content-type": "text/html"}),
     "não está pública"),
    (httpx.Response(404), "inacessível"),
    (httpx.Response(403), "inacessível"),
    (httpx.Response(500), "500"),
    (httpx.Response(200, content=b"x" * 50, headers={"content-type": "text/csv"}), "limite"),
])
def test_baixar_aba_falhas(resposta, msg):
    with pytest.raises(ErroFonte, match=msg):
        baixar_aba(ID, "123", 10, cliente(lambda r: resposta))


def test_baixar_aba_rejeita_id_e_gid_invalidos():
    for sid, gid in [("curto", "1"), (ID, "abc"), ("../../etc", "1"), (ID + "/x", "1")]:
        with pytest.raises(ErroFonte, match="inválida"):
            baixar_aba(sid, gid, 10, cliente(csv_ok))


def test_erro_de_rede():
    def cai(request):
        raise httpx.ConnectError("sem rede")
    with pytest.raises(ErroFonte, match="não foi possível"):
        baixar_aba(ID, "123", 10, cliente(cai))


@pytest.fixture()
def config(monkeypatch):
    monkeypatch.setattr(settings, "sheets_id", ID)
    monkeypatch.setattr(settings, "sheets_gids", "1,2,3")
    monkeypatch.setattr(settings, "sync_intervalo_s", 0)
    monkeypatch.setattr(importacoes, "_ultima_sync", 0.0)


def sync(client, auth):
    return client.post("/admin/importacoes/sincronizar", headers=auth)


@pytest.mark.integration
def test_sync_exige_admin(client, config):
    assert client.post("/admin/importacoes/sincronizar").status_code == 401


@pytest.mark.integration
def test_sync_nao_configurada(client, auth, monkeypatch):
    monkeypatch.setattr(settings, "sheets_id", "")
    assert sync(client, auth).status_code == 503


@pytest.mark.skipif(not AMOSTRA.exists(), reason="data/sample ausente")
@pytest.mark.integration
def test_sync_importa_cada_aba_e_e_idempotente(client, auth, config, monkeypatch):
    monkeypatch.setattr(importacoes, "baixar_aba", lambda *a, **k: AMOSTRA.read_bytes())
    r = sync(client, auth)
    assert r.status_code == 200
    corpo = r.json()
    assert len(corpo["abas"]) == 3
    assert corpo["inseridos"] == 6 and corpo["ignorados"] == 12  # mesma amostra 3x
    lotes = client.get("/admin/importacoes", headers=auth).json()["itens"][:3]
    assert {lote["origem"] for lote in lotes} == {"GOOGLE_SHEETS"}
    monkeypatch.setattr(importacoes, "_ultima_sync", 0.0)
    assert sync(client, auth).json()["inseridos"] == 0


@pytest.mark.skipif(not AMOSTRA.exists(), reason="data/sample ausente")
@pytest.mark.integration
def test_sync_falha_parcial(client, auth, config, monkeypatch):
    def fonte(sid, gid, limite):
        if gid == "2":
            raise ErroFonte("planilha inacessível")
        return AMOSTRA.read_bytes()

    monkeypatch.setattr(importacoes, "baixar_aba", fonte)
    r = sync(client, auth)
    assert r.status_code == 200
    status = {a["gid"]: a["status"] for a in r.json()["abas"]}
    assert status == {"1": "CONCLUIDO", "2": "FALHOU", "3": "CONCLUIDO"}


@pytest.mark.integration
def test_sync_todas_falham(client, auth, config, monkeypatch):
    def fonte(sid, gid, limite):
        raise ErroFonte("não está pública")

    monkeypatch.setattr(importacoes, "baixar_aba", fonte)
    r = sync(client, auth)
    assert r.status_code == 502 and len(r.json()["abas"]) == 3


@pytest.mark.integration
def test_sync_respeita_intervalo(client, auth, config, monkeypatch):
    monkeypatch.setattr(importacoes, "baixar_aba", lambda *a, **k: b"")
    monkeypatch.setattr(settings, "sync_intervalo_s", 60)
    sync(client, auth)
    r = sync(client, auth)
    assert r.status_code == 429 and "Retry-After" in r.headers
