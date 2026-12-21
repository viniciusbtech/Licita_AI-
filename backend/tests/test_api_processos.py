"""KPIs e consultas com um conjunto pequeno de dados de resultado conhecido.

Data-base 2026-12-01 e alerta de 15 dias. Todos os dados são desfeitos (rollback) no fim.
"""
import pytest
from sqlalchemy import text

from app.db import get_conn
from app.main import app

pytestmark = pytest.mark.integration

#  (modalidade, numero, objeto, demandante, tipo, valor_est, valor_fin, situacao, setor,
#   abertura, entrada_etapa, ult_mov, encerramento)
DADOS = [
    ("Pregão", "P-1", "Computadores", "UNIDADE A", "BENS", "1000.00", None,
     "PGF", "PGF", "2026-01-10", "2026-11-01", "2026-11-10", None),
    ("Pregão", "P-2", "=2+2", "UNIDADE A", "SERVIÇOS", "2000.50", None,
     "EDITAL", "CCL", "2026-02-10", "2026-11-20", "2026-11-25", None),
    ("Dispensa", "D-1/2026", "Cadeiras", "UNIDADE B", "BENS", None, None,
     "PESQUISA DE PREÇOS", "CCL", "2026-03-01", None, None, None),
    ("Dispensa", "D-2", "Papel", "UNIDADE B", "BENS", "0.00", "100.00",
     "CONCLUÍDO", "ENCERRADO", "2026-04-01", "2026-04-11", "2026-04-11", "2026-04-11"),
    ("Inexigibilidade", "I-1", "Curso", "UNIDADE A", "SERVIÇOS", "500.00", "450.25",
     "HOMOLOGADO", "ENCERRADO", "2026-04-01", "2026-04-21", "2026-04-21", "2026-04-21"),
    ("Inexigibilidade", "I-2", "Tinta", "UNIDADE B", "BENS", "300.00", None,
     "ARQUIVADO PELO DEMANDANTE", "ENCERRADO", "2026-05-05", "2026-05-06", "2026-05-06",
     "2026-05-06"),
    ("Pregão", "P-3", "Mesas", "UNIDADE A", "BENS", "7000.00", None,
     "DESERTO", "ENCERRADO", "2026-05-05", "2026-06-04", "2026-06-04", "2026-06-04"),
    ("Pregão", "P-4", "Taxa 100% fictícia", "UNIDADE B", "BENS", "100.00", None,
     "SITUACAO NOVA", "CCL", "2026-08-01", "2026-08-02", "2026-08-02", None),
]


@pytest.fixture()
def api(client):
    """Cliente com dados controlados e sem autenticação (rotas públicas)."""
    conn = app.dependency_overrides[get_conn]  # a conexão isolada do fixture `client`
    c = next(conn())
    c.execute(text("INSERT INTO configuracao (chave, valor) VALUES ('data_base', '2026-12-01') "
                   "ON CONFLICT (chave) DO UPDATE SET valor = EXCLUDED.valor"))
    c.execute(text("UPDATE configuracao SET valor='15' WHERE chave='alerta_dias'"))
    for d in DADOS:
        c.execute(text(
            "INSERT INTO processo (modalidade, numero_processo, objeto, demandante, tipo, "
            "valor_estimado, valor_final, situacao, setor_atual, data_abertura, "
            "data_entrada_etapa, data_ultima_movimentacao, data_encerramento) VALUES "
            "(:a,:b,:c,:d,:e,:f,:g,:h,:i,:j,:k,:l,:m)"),
            dict(zip("abcdefghijklm", d, strict=True)))
    return client


# ---------- KPIs (T046, T047, T052) ----------
def test_kpis_sem_filtro(api):
    k = api.get("/kpis").json()
    assert k["total_processos"] == 8 and k["ativos"] == 3
    assert k["valor_total_estimado"] == 10900.50  # o valor nulo fica fora, o zero entra
    assert k["valor_ativos"] == 3000.50
    assert k["valor_final_total"] == 550.25
    assert k["sem_valor_estimado"] == 1
    assert k["tempo_medio_em_aberto_dias"] == 298.0  # (325 + 294 + 275) / 3
    assert k["mediana_em_aberto_dias"] == 294.0
    assert k["tempo_medio_tramitacao_dias"] == pytest.approx(15.25, abs=0.06)  # 10, 20, 1, 30
    assert k["mediana_tramitacao_dias"] == 15.0
    assert k["em_alerta"] == 1  # só P-1 (21 dias); P-2 tem 6; D-1 não tem movimentação
    assert k["ativos_sem_movimentacao"] == 1
    assert k["alerta_dias"] == 15 and k["data_referencia"] == "2026-12-01"
    assert k["por_grupo"] == {"EM_ANDAMENTO": 3, "HOMOLOGADO": 1, "CONCLUIDO": 1,
                              "DESERTO": 1, "ARQUIVADO": 1, "DESCONHECIDO": 1}


def test_kpis_filtros_combinados(api):
    k = api.get("/kpis", params={"modalidade": "Inexigibilidade", "tipo": "BENS"}).json()
    assert k["total_processos"] == 1 and k["valor_total_estimado"] == 300.0
    assert k["ativos"] == 0 and k["tempo_medio_em_aberto_dias"] is None


def test_kpis_so_zero_e_vazio(api):
    zero = api.get("/kpis", params={"busca": "Papel"}).json()
    assert zero["valor_total_estimado"] == 0.0 and zero["total_processos"] == 1
    vazio = api.get("/kpis", params={"busca": "inexistente-xyz"}).json()
    assert vazio["total_processos"] == 0 and vazio["valor_total_estimado"] == 0.0
    assert vazio["tempo_medio_tramitacao_dias"] is None and vazio["em_alerta"] == 0


def test_kpis_respeitam_a_data_base(api, client):
    c = next(app.dependency_overrides[get_conn]())
    c.execute(text("UPDATE configuracao SET valor='2026-11-12' WHERE chave='data_base'"))
    k = api.get("/kpis").json()
    assert k["data_referencia"] == "2026-11-12" and k["em_alerta"] == 0  # P-1: 2 dias


# ---------- listagem, ordenação, filtros (T043, T045) ----------
def test_paginacao_e_ordenacao_estavel(api):
    pg = lambda n: api.get("/processos", params={  # noqa: E731
        "tamanho": 3, "pagina": n, "ordenar_por": "numero_processo", "ordem": "asc"}).json()
    p1, p2, p3 = pg(1), pg(2), pg(3)
    assert p1["total"] == 8 and len(p1["itens"]) == 3 and len(p3["itens"]) == 2
    nums = [i["numero_processo"] for p in (p1, p2, p3) for i in p["itens"]]
    assert nums == sorted(nums) and len(set(nums)) == 8  # sem repetir nem pular


def test_ordenar_por_valor_com_nulos_no_fim(api):
    itens = api.get("/processos", params={"ordenar_por": "valor_estimado", "ordem": "desc"}
                    ).json()["itens"]
    assert itens[0]["numero_processo"] == "P-3" and itens[-1]["valor_estimado"] is None


@pytest.mark.parametrize("params,esperado", [
    ({"modalidade": "Pregão"}, 4),
    ({"modalidade": ["Pregão", "Dispensa"]}, 6),
    ({"modalidade": "pregao"}, 4),
    ({"situacao": "PGF"}, 1),
    ({"grupo": "ARQUIVADO"}, 1),
    ({"demandante": "unidade b"}, 4),
    ({"tipo": "serviços"}, 2),
    ({"data_inicio": "2026-04-01", "data_fim": "2026-04-30"}, 2),
    ({"em_alerta": True}, 1),
    ({"ativo": True}, 3),
    ({"modalidade": "Inexigibilidade", "tipo": "BENS"}, 1),
    ({"busca": "p-1"}, 1),
    ({"busca": "cadeiras"}, 1),
    ({"busca": "unidade a"}, 4),
    ({"busca": "%"}, 1),   # só o objeto com "100%" — o % é literal, não curinga
    ({"busca": "_"}, 0),
    ({"busca": "'; DROP TABLE processo; --"}, 0),
])
def test_filtros(api, params, esperado):
    assert api.get("/processos", params=params).json()["total"] == esperado


# ---------- detalhe (T044) ----------
def test_detalhe(api):
    r = api.get("/processos/pregao/P-1")
    assert r.status_code == 200
    d = r.json()
    assert d["dias_sem_movimentacao"] == 21 and d["em_alerta"] is True
    assert d["forma_contratacao"] == "Licitação" and d["valor_estimado"] == 1000.0


def test_detalhe_com_barra_no_numero(api):
    r = api.get("/processos/Dispensa/D-1/2026")
    assert r.status_code == 200 and r.json()["valor_estimado"] is None
    assert r.json()["forma_contratacao"] == "Contratação direta"


def test_detalhe_inexistente(api):
    for url in ("/processos/pregao/NAO", "/processos/xyz/P-1"):
        r = api.get(url)
        assert r.status_code == 404 and r.json()["codigo"] == "nao_encontrado"


# ---------- gráficos (T048, T049) ----------
def test_distribuicoes(api):
    d = api.get("/graficos/distribuicao", params={"por": "modalidade"}).json()
    assert {i["chave"]: i["quantidade"] for i in d["itens"]} == {
        "Pregão": 4, "Dispensa": 2, "Inexigibilidade": 2}
    assert d["itens"][0]["chave"] == "Pregão" and d["itens"][0]["valor_estimado"] == 10100.5
    t = api.get("/graficos/distribuicao", params={"por": "tipo"}).json()
    assert {i["chave"]: i["quantidade"] for i in t["itens"]} == {"BENS": 6, "SERVIÇOS": 2}
    g = api.get("/graficos/distribuicao", params={"por": "grupo", "modalidade": "Dispensa"}
                ).json()
    assert {i["chave"]: i["quantidade"] for i in g["itens"]} == {"EM_ANDAMENTO": 1, "CONCLUIDO": 1}


def test_distribuicao_por_invalido(api):
    assert api.get("/graficos/distribuicao", params={"por": "senha"}).status_code == 422
    assert api.get("/graficos/distribuicao").status_code == 422


def test_evolucao_mensal_preenche_meses_vazios(api):
    itens = api.get("/graficos/evolucao-mensal").json()["itens"]
    assert [i["mes"] for i in itens] == [f"2026-0{m}" for m in range(1, 9)]
    assert [i["quantidade"] for i in itens] == [1, 1, 1, 2, 2, 0, 0, 1]
    assert itens[5]["valor_estimado"] == 0.0
    assert api.get("/graficos/evolucao-mensal", params={"busca": "zzz"}).json() == {"itens": []}


def test_etapas_permanencia(api):
    e = api.get("/graficos/etapas").json()
    por = {i["situacao"]: i for i in e["itens"]}
    assert set(por) == {"PGF", "EDITAL", "PESQUISA DE PREÇOS"}  # só ativos
    assert por["PGF"]["dias_medios_na_etapa"] == 30.0 and por["PGF"]["em_alerta"] == 1
    assert por["EDITAL"]["dias_maximo_na_etapa"] == 11
    assert por["PESQUISA DE PREÇOS"]["dias_medios_na_etapa"] is None  # sem data de entrada


def test_filtros_opcoes(api):
    o = api.get("/filtros").json()
    assert o["modalidades"] == ["Dispensa", "Inexigibilidade", "Pregão"]
    assert o["periodo"] == {"inicio": "2026-01-10", "fim": "2026-08-01"}
    assert o["total_geral"] == 8 and o["demandantes"] == ["UNIDADE A", "UNIDADE B"]
    assert {"situacao": "SITUACAO NOVA", "grupo": "DESCONHECIDO"} in o["situacoes"]


# ---------- exportação CSV (T050) ----------
def test_exportacao_csv(api):
    r = api.get("/processos/exportar.csv", params={"modalidade": "Pregão", "ordenar_por":
                                                    "numero_processo", "ordem": "asc"})
    assert r.status_code == 200 and r.headers["x-truncado"] == "false"
    assert r.headers["x-total-exportado"] == "4"
    assert "attachment" in r.headers["content-disposition"]
    linhas = r.content.decode("utf-8-sig").splitlines()
    assert len(linhas) == 5 and linhas[0].startswith("Número do processo;Modalidade")
    p1 = linhas[1].split(";")
    assert p1[0] == "P-1" and p1[6] == "1000,00" and p1[10] == "10/01/2026"
    assert p1[13] == "Sim"  # em alerta


def test_exportacao_neutraliza_formulas_e_usa_o_filtro_inteiro(api):
    texto = api.get("/processos/exportar.csv", params={"busca": "2+2"}).content.decode("utf-8-sig")
    assert ";'=2+2;" in texto and ";=2+2;" not in texto
    todos = api.get("/processos/exportar.csv").content.decode("utf-8-sig").splitlines()
    assert len(todos) == 9  # 8 processos, não só a página atual


# ---------- erros padronizados (T051) ----------
@pytest.mark.parametrize("url", [
    "/processos?tamanho=0", "/processos?tamanho=101", "/processos?pagina=0",
    "/processos?data_inicio=ontem", "/processos?data_inicio=2026-05-01&data_fim=2026-01-01",
    "/processos?ordenar_por=1;DROP", "/processos?ordem=sideways", "/processos?tipo=outro",
    "/processos?grupo=XYZ", "/processos?modalidade=concorrencia",
    "/processos?busca=" + "a" * 101,
])
def test_parametros_invalidos_viram_422_padronizado(api, url):
    r = api.get(url)
    assert r.status_code == 422
    corpo = r.json()
    assert corpo["codigo"] == "validacao" and isinstance(corpo["detail"], str)


def test_erro_de_validacao_lista_campos_sem_ecoar_valores(api):
    corpo = api.get("/processos?tamanho=abc").json()
    assert corpo["erros"][0]["campo"] == "tamanho" and "abc" not in str(corpo)


def test_rota_inexistente_e_metodo_errado(api):
    r = api.get("/nada")
    assert r.status_code == 404 and r.json()["codigo"] == "nao_encontrado"
    r = api.post("/kpis")
    assert r.status_code == 405 and r.json()["codigo"] == "metodo_nao_permitido"


def test_rotas_publicas_nao_exigem_login(api):
    for url in ("/kpis", "/processos", "/filtros", "/graficos/etapas"):
        assert api.get(url).status_code == 200
