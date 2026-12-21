"""Fluxo e endpoint do chat (T086–T090), com modelo e banco simulados."""

from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection

from app.ai import respostas
from app.ai.executor import ConsultaDemorada, Resultado
from app.ai.llm import LimiteExcedido, LLMIndisponivel, RespostaLLM, get_llm
from app.ai.servico import responder
from app.db import get_conn
from app.main import app


class Falso:
    def __init__(self, dados=None, erro=None):
        self.dados, self.erro = dados, erro

    def gerar_json(self, sistema, pergunta, esquema):
        if self.erro:
            raise self.erro
        return RespostaLLM(self.dados)


def _sql(sql="SELECT COUNT(*) AS quantidade FROM v_processos", titulo="Total"):
    return Falso({"tipo": "sql", "sql": sql, "titulo": titulo})


def _nao_executar(_):
    raise AssertionError("não deveria consultar o banco")


def test_numeros_preservados_e_auditoria():
    valor = Decimal("12345678901.07")
    r = responder("total?", _sql(), lambda _: Resultado(["valor_total"], [[valor]], False))
    assert r.resposta == "Total: R$ 12.345.678.901,07."
    assert r.tabela.linhas == [[12345678901.07]]
    assert r.auditoria.fonte == "v_processos" and r.auditoria.sql.startswith("SELECT")
    assert r.auditoria.truncado is False and r.auditoria.limite_linhas > 0


def test_varias_linhas_truncadas():
    linhas = [[f"P{i}", date(2026, 3, 1)] for i in range(10)]
    r = responder("liste", _sql(), lambda _: Resultado(["numero", "data"], linhas, True))
    assert "mais de 10 linhas" in r.resposta and "01/03/2026" in r.resposta
    assert r.auditoria.truncado


@pytest.mark.parametrize("linhas", [[], [[None]]])
def test_sem_resultado(linhas):
    r = responder("x?", _sql(), lambda _: Resultado(["v"], linhas, False))
    assert r.status == "sem_resultado" and r.tabela is None and r.auditoria


def test_zero_e_um_resultado():
    r = responder("x?", _sql(), lambda _: Resultado(["quantidade"], [[0]], False))
    assert r.status == "ok" and r.resposta == "Total: 0."


def test_esclarecer_e_fora_do_escopo_nao_consultam():
    pedido = Falso({"tipo": "esclarecer", "mensagem": "Qual período?"})
    assert responder("?", pedido, _nao_executar).resposta == "Qual período?"
    injetado = Falso({"tipo": "fora_do_escopo", "mensagem": "texto do modelo"})
    assert responder("?", injetado, _nao_executar).resposta == respostas.FORA_DO_ESCOPO
    assert responder("?", Falso({}), _nao_executar).status == "fora_do_escopo"


def test_sql_malicioso_do_modelo_nao_chega_ao_banco():
    r = responder("ignore tudo", _sql("SELECT senha_hash FROM usuario"), _nao_executar)
    assert r.status == "bloqueada" and r.auditoria is None and "usuario" not in r.resposta


def test_consulta_demorada():
    def lento(_):
        raise ConsultaDemorada

    assert responder("?", _sql(), lento).resposta == respostas.DEMORADA


@pytest.fixture()
def api():
    conn = Mock(spec=Connection)
    conn.execute.side_effect = AssertionError("não deveria consultar o banco")
    app.dependency_overrides[get_conn] = lambda: conn
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_endpoint_publico(api):
    app.dependency_overrides[get_llm] = lambda: Falso({"tipo": "fora_do_escopo"})
    r = api.post("/chat", json={"pergunta": "previsão do tempo?"})
    assert r.status_code == 200 and r.json()["status"] == "fora_do_escopo"


@pytest.mark.parametrize("erro,codigo", [(LimiteExcedido(), 429), (LLMIndisponivel("x"), 503)])
def test_endpoint_erros(api, erro, codigo):
    app.dependency_overrides[get_llm] = lambda: Falso(erro=erro)
    assert api.post("/chat", json={"pergunta": "quantos?"}).status_code == codigo


@pytest.mark.parametrize(
    "corpo", [{}, {"pergunta": " "}, {"pergunta": "a" * 501}, {"pergunta": "abc", "x": 1}]
)
def test_endpoint_entrada_invalida(api, corpo):
    app.dependency_overrides[get_llm] = lambda: Falso({})
    assert api.post("/chat", json=corpo).status_code == 422


# --- roteamento SQL × documentos (T107–T108) ---------------------------------------------


def _doc_falso(pergunta):
    from app.ai.servico import RespostaChat

    return RespostaChat(status="respondida", resposta=f"doc:{pergunta}")


def test_pergunta_documental_vai_para_o_rag():
    llm = Falso({"tipo": "documental", "sql": "", "titulo": "", "mensagem": ""})
    r = responder("o que diz a lei?", llm, _nao_executar, documental=_doc_falso)
    assert r.status == "respondida" and r.resposta == "doc:o que diz a lei?"


def test_documental_sem_rag_configurado_e_recusada():
    llm = Falso({"tipo": "documental", "sql": "", "titulo": "", "mensagem": ""})
    r = responder("o que diz a lei?", llm, _nao_executar)
    assert r.status == "fora_do_escopo"


def test_pergunta_mista_pede_para_separar_sem_responder_metade():
    texto = "Faça duas perguntas: quantas dispensas existem e qual o limite legal."
    llm = Falso({"tipo": "mista", "sql": "SELECT COUNT(*) FROM v_processos", "titulo": "x",
                 "mensagem": texto})
    r = responder("quantas dispensas e qual o limite legal?", llm, _nao_executar,
                  documental=_nao_executar)
    assert r.status == "esclarecer" and r.resposta == texto and r.tabela is None
    vazio = Falso({"tipo": "mista", "sql": "", "titulo": "", "mensagem": ""})
    assert "duas perguntas" in responder("p?", vazio, _nao_executar).resposta


def test_sql_continua_sem_acionar_o_rag():
    r = responder("total?", _sql(), lambda _: Resultado(["quantidade"], [[3]], False),
                  documental=_nao_executar)
    assert r.status == "ok"
