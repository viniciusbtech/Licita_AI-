from pathlib import Path

import jwt
import pytest

from app.config import settings

pytestmark = pytest.mark.integration

CSV = (
    "modalidade;numero_processo;objeto;demandante;tipo;data_abertura;situacao;setor_atual\n"
    "Pregão;API-1/2026;Objeto;U;BENS;2026-01-10;PGF;PGF\n"
    "Pregão;API-2/2026;Objeto;U;BENS;31/02/2026;PGF;PGF\n"
    "Dispensa;API-3/2026;=cmd();U;BENS;2026-01-10;PGF;PGF\n"
)


def enviar(client, auth, nome="a.csv", conteudo=None):
    conteudo = CSV.encode() if conteudo is None else conteudo
    files = {"arquivo": (nome, conteudo)}
    return client.post("/admin/importacoes", headers=auth, files=files)


def test_login_ok_e_me(client, auth):
    r = client.get("/auth/me", headers=auth)
    assert r.json() == {"email": "admin@teste.local", "role": "ADMIN"}


@pytest.mark.parametrize("email,senha", [("admin@teste.local", "errada"), ("x@y.z", "qualquer")])
def test_login_invalido(client, email, senha):
    r = client.post("/auth/login", json={"email": email, "password": senha})
    assert r.status_code == 401
    assert r.json()["detail"] == "e-mail ou senha inválidos"


def test_rotas_exigem_admin(client):
    assert client.get("/admin/importacoes").status_code == 401
    assert client.post("/admin/importacoes", files={"arquivo": ("a.csv", b"x")}).status_code == 401
    h = {"Authorization": "Bearer lixo"}
    assert client.get("/admin/importacoes", headers=h).status_code == 401


def test_token_expirado(client):
    expirado = jwt.encode({"sub": "1", "exp": 1}, settings.jwt_secret, algorithm="HS256")
    h = {"Authorization": f"Bearer {expirado}"}
    assert client.get("/auth/me", headers=h).status_code == 401


def test_upload_e_historico(client, auth):
    antes = client.get("/admin/importacoes", headers=auth).json()["total"]
    r = enviar(client, auth)
    assert r.status_code == 201
    corpo = r.json()
    assert (corpo["inseridos"], corpo["com_erro"]) == (2, 1)
    lista = client.get("/admin/importacoes", headers=auth).json()
    assert lista["total"] == antes + 1 and lista["itens"][0]["id"] == corpo["lote_id"]
    det = client.get(f"/admin/importacoes/{corpo['lote_id']}", headers=auth).json()
    assert det["status"] == "CONCLUIDO" and det["linhas_lidas"] == 3


def test_relatorio_de_erros_json_e_csv(client, auth):
    lote = enviar(client, auth).json()["lote_id"]
    js = client.get(f"/admin/importacoes/{lote}/erros", headers=auth).json()
    assert js["total"] == 1 and js["itens"][0]["linha"] == 3
    assert js["itens"][0]["campo"] == "data_abertura"
    r = client.get(f"/admin/importacoes/{lote}/erros?formato=csv", headers=auth)
    assert r.headers["content-type"].startswith("text/csv")
    assert "data_abertura" in r.text and "31/02/2026" in r.text


def test_csv_de_erros_neutraliza_formulas(client, auth):
    conteudo = CSV.replace("31/02/2026", "=1+1").encode()
    lote = enviar(client, auth, conteudo=conteudo).json()["lote_id"]
    r = client.get(f"/admin/importacoes/{lote}/erros?formato=csv", headers=auth)
    assert ";'=1+1" in r.text or "'=1+1" in r.text


def test_tipo_e_tamanho(client, auth, monkeypatch):
    assert enviar(client, auth, nome="a.exe", conteudo=b"x").status_code == 415
    assert enviar(client, auth, nome="../../a.txt", conteudo=b"x").status_code == 415
    monkeypatch.setattr(settings, "upload_max_mb", 0)
    assert enviar(client, auth).status_code == 413


def test_arquivo_invalido_vira_422_e_registra_lote(client, auth):
    r = enviar(client, auth, conteudo=b"coluna_a;coluna_b\n1;2\n")
    assert r.status_code == 422 and "obrigatórias" in r.json()["detail"]
    lista = client.get("/admin/importacoes", headers=auth).json()
    assert lista["itens"][0]["status"] == "FALHOU"


def test_lote_inexistente(client, auth):
    assert client.get("/admin/importacoes/999999", headers=auth).status_code == 404
    assert client.get("/admin/importacoes/999999/erros", headers=auth).status_code == 404


def test_amostra_real_pelo_endpoint(client, auth):
    arq = Path(__file__).resolve().parents[2] / "data" / "sample" / "amostra_invalida.xlsx"
    if not arq.exists():
        pytest.skip("data/sample ausente")
    r = enviar(client, auth, nome=arq.name, conteudo=arq.read_bytes())
    assert (r.json()["inseridos"], r.json()["com_erro"]) == (3, 6)
