"""RAG com PostgreSQL/pgvector: envio admin, atualização, remoção e busca (T097–T105).

Embeddings e modelo são simulados; o banco é real e tudo é desfeito (rollback) ao final.
"""

import os
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.ai.llm import LimiteExcedido, LLMIndisponivel, RespostaLLM, get_llm
from app.auth import hash_senha
from app.db import get_conn
from app.main import app
from app.rag import ingestao, repositorio
from app.rag.config import rag_settings
from app.routers.chat import get_embedder_consulta
from app.routers.documentos import get_embedder
from tests.pdfs import embedder_falso, fazer_pdf, vetor_falso

pytestmark = pytest.mark.integration

SENHA = "senha-de-teste-123"
LEI = fazer_pdf([
    "Art. 74. E inexigivel a licitacao quando inviavel a competicao, em especial nos casos de "
    "fornecedor exclusivo e de servicos tecnicos especializados.",
    "Art. 75. E dispensavel a licitacao para obras e servicos de engenharia de pequeno valor.",
])
MANUAL = fazer_pdf([
    "O pregoeiro conduz a sessao publica e analisa os lances apresentados pelos licitantes "
    "durante a fase competitiva do pregao eletronico.",
])


@pytest.fixture()
def api(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.connect() as conn:
        tx = conn.begin()
        conn.execute(text("DELETE FROM documento"))
        conn.execute(
            text("INSERT INTO usuario (email, senha_hash) VALUES ('admin@teste.local', :h)"),
            {"h": hash_senha(SENHA)},
        )

        @contextmanager
        def mesma_conexao():
            yield conn

        monkeypatch.setattr(ingestao, "abrir_transacao", mesma_conexao)
        app.dependency_overrides[get_conn] = lambda: (yield conn)
        app.dependency_overrides[get_embedder] = lambda: embedder_falso
        app.dependency_overrides[get_embedder_consulta] = lambda: embedder_falso
        cliente = TestClient(app)
        cliente.conn = conn
        yield cliente
        app.dependency_overrides.clear()
        tx.rollback()


@pytest.fixture()
def auth(api):
    r = api.post("/auth/login", json={"email": "admin@teste.local", "password": SENHA})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def enviar(api, auth, nome, conteudo, tipo="application/pdf"):
    return api.post("/admin/documentos", headers=auth, files={"arquivo": (nome, conteudo, tipo)})


def doc(api, auth, doc_id):
    return api.get(f"/admin/documentos/{doc_id}", headers=auth).json()


def test_rotas_exigem_admin(api):
    for metodo, url in [("get", "/admin/documentos"), ("post", "/admin/documentos"),
                        ("get", "/admin/documentos/1"), ("post", "/admin/documentos/1/reindexar"),
                        ("delete", "/admin/documentos/1")]:
        assert getattr(api, metodo)(url).status_code == 401
        r = getattr(api, metodo)(url, headers={"Authorization": "Bearer falso"})
        assert r.status_code == 401


def test_envio_indexa_com_paginas_e_trechos(api, auth):
    r = enviar(api, auth, "Lei.pdf", LEI)
    assert r.status_code == 202 and r.json()["acao"] == "criado"
    d = doc(api, auth, r.json()["id"])
    assert d["status"] == "INDEXADO" and d["paginas"] == 2 and d["trechos"] >= 2
    paginas = api.conn.execute(
        text("SELECT DISTINCT pagina FROM documento_trecho WHERE documento_id = :i ORDER BY 1"),
        {"i": d["id"]},
    ).scalars().all()
    assert paginas == [1, 2]
    assert [x["nome"] for x in api.get("/admin/documentos", headers=auth).json()] == ["Lei.pdf"]


def test_validacoes_do_envio(api, auth, monkeypatch):
    assert enviar(api, auth, "dados.csv", b"a,b").status_code == 415
    assert enviar(api, auth, "falso.pdf", b"isto nao e um pdf").status_code == 422
    assert enviar(api, auth, "../../etc/x.txt", LEI).status_code == 415
    monkeypatch.setattr(rag_settings, "rag_upload_max_mb", 0)
    assert enviar(api, auth, "Lei.pdf", LEI).status_code == 413
    assert api.get("/admin/documentos", headers=auth).json() == []


def test_nome_com_caminho_e_normalizado(api, auth):
    r = enviar(api, auth, "C:\\pasta\\..\\Lei.pdf", LEI)
    assert r.status_code == 202 and r.json()["nome"] == "Lei.pdf"


def test_reenvio_igual_e_conteudo_duplicado(api, auth):
    primeiro = enviar(api, auth, "Lei.pdf", LEI).json()
    de_novo = enviar(api, auth, "Lei.pdf", LEI).json()
    assert de_novo["acao"] == "inalterado" and de_novo["id"] == primeiro["id"]
    copia = enviar(api, auth, "Copia.pdf", LEI)
    assert copia.status_code == 409
    assert len(api.get("/admin/documentos", headers=auth).json()) == 1


def test_modelo_antigo_excluido_da_busca_e_reenvio_reindexa(api, auth):
    doc_id = enviar(api, auth, "Lei.pdf", LEI).json()["id"]
    api.conn.execute(text("UPDATE documento SET embedding_model = 'modelo-antigo' WHERE id = :i"),
                     {"i": doc_id})
    assert repositorio.buscar(api.conn, vetor_falso("licitacao")) == []
    assert repositorio.buscar(api.conn, vetor_falso("licitacao"), "licitacao") == []
    assert enviar(api, auth, "Lei.pdf", LEI).json()["acao"] == "reprocessado"
    assert repositorio.buscar(api.conn, vetor_falso("licitacao"))


def test_pdf_sem_texto(api, auth):
    r = enviar(api, auth, "Escaneado.pdf", fazer_pdf(["", ""]))
    d = doc(api, auth, r.json()["id"])
    assert d["status"] == "SEM_TEXTO" and d["trechos"] == 0 and d["paginas"] == 2
    assert repositorio.buscar(api.conn, vetor_falso("licitacao")) == []


def test_atualizacao_troca_a_versao_sem_deixar_trechos_antigos(api, auth):
    doc_id = enviar(api, auth, "Lei.pdf", LEI).json()["id"]
    novo = fazer_pdf(["Art. 99. Texto totalmente novo sobre registro de precos e atas vigentes."])
    r = enviar(api, auth, "Lei.pdf", novo)
    assert r.json()["acao"] == "atualizado" and r.json()["id"] == doc_id
    d = doc(api, auth, doc_id)
    assert d["versao"] == 2 and d["status"] == "INDEXADO" and d["paginas"] == 1
    versoes = api.conn.execute(
        text("SELECT DISTINCT versao FROM documento_trecho WHERE documento_id = :i"), {"i": doc_id}
    ).scalars().all()
    assert versoes == [2]
    textos = " ".join(a.texto for a in repositorio.buscar(api.conn, vetor_falso("inexigivel")))
    assert "inexigivel" not in textos and "registro de precos" in textos


def test_falha_ao_atualizar_mantem_a_versao_anterior(api, auth):
    doc_id = enviar(api, auth, "Lei.pdf", LEI).json()["id"]

    def quebrado():
        def f(_):
            raise LLMIndisponivel("fora do ar")
        return f

    app.dependency_overrides[get_embedder] = quebrado
    novo = fazer_pdf(["Conteudo novo que nao chegara a ser indexado ok."])
    r = enviar(api, auth, "Lei.pdf", novo)
    assert r.json()["acao"] == "atualizado"
    d = doc(api, auth, doc_id)
    assert d["status"] == "INDEXADO" and d["versao"] == 1 and d["trechos"] >= 2
    assert "indisponível" in d["mensagem"]
    assert repositorio.buscar(api.conn, vetor_falso("inexigivel"))  # a antiga continua servindo


def test_falha_na_primeira_indexacao_marca_falhou_e_permite_reenviar(api, auth):
    app.dependency_overrides[get_embedder] = lambda: (lambda _: (_ for _ in ()).throw(
        LLMIndisponivel("x")))
    doc_id = enviar(api, auth, "Lei.pdf", LEI).json()["id"]
    d = doc(api, auth, doc_id)
    assert d["status"] == "FALHOU" and d["trechos"] == 0 and d["mensagem"]
    app.dependency_overrides[get_embedder] = lambda: embedder_falso
    r = enviar(api, auth, "Lei.pdf", LEI)
    assert r.json()["acao"] == "reprocessado" and r.json()["id"] == doc_id
    assert doc(api, auth, doc_id)["status"] == "INDEXADO"


def test_indexacao_em_andamento_bloqueia_novo_envio(api, auth):
    doc_id = enviar(api, auth, "Lei.pdf", LEI).json()["id"]
    api.conn.execute(text("UPDATE documento SET status = 'INDEXANDO', atualizado_em = now() "
                          "WHERE id = :i"), {"i": doc_id})
    outro = fazer_pdf(["Outro conteudo qualquer aqui."])
    assert enviar(api, auth, "Lei.pdf", outro).status_code == 409
    assert api.post(f"/admin/documentos/{doc_id}/reindexar", headers=auth).status_code == 409
    # indexação "esquecida" (a API reiniciou no meio) pode ser retomada
    api.conn.execute(text("UPDATE documento SET atualizado_em = now() - interval '1 hour' "
                          "WHERE id = :i"), {"i": doc_id})
    assert api.post(f"/admin/documentos/{doc_id}/reindexar", headers=auth).status_code == 202


def test_reindexar_regera_vetores_sem_mudar_versao(api, auth):
    doc_id = enviar(api, auth, "Lei.pdf", LEI).json()["id"]
    antes = api.conn.execute(text("SELECT count(*) FROM documento_trecho")).scalar_one()
    # estraga os vetores (todos iguais): a busca deixa de distinguir as páginas
    api.conn.execute(text("UPDATE documento_trecho SET embedding = CAST(:v AS vector)"),
                     {"v": repositorio.vetor_sql(vetor_falso("zzzz qqqq"))})
    consulta = vetor_falso("obras de engenharia de pequeno valor")
    assert len({round(a.distancia, 6) for a in repositorio.buscar(api.conn, consulta)}) == 1

    r = api.post(f"/admin/documentos/{doc_id}/reindexar", headers=auth)
    assert r.status_code == 202
    d = doc(api, auth, doc_id)
    assert d["status"] == "INDEXADO" and d["versao"] == 1 and d["trechos"] == antes
    assert repositorio.buscar(api.conn, consulta, k=1)[0].pagina == 2
    assert api.post("/admin/documentos/999999/reindexar", headers=auth).status_code == 404


def test_remocao_nao_deixa_vetores_orfaos(api, auth):
    a = enviar(api, auth, "Lei.pdf", LEI).json()["id"]
    b = enviar(api, auth, "Manual.pdf", MANUAL).json()["id"]
    assert api.delete(f"/admin/documentos/{a}", headers=auth).status_code == 204
    assert api.delete(f"/admin/documentos/{a}", headers=auth).status_code == 404
    por_doc = dict(api.conn.execute(
        text("SELECT documento_id, count(*) FROM documento_trecho GROUP BY 1")).all())
    assert list(por_doc) == [b]
    orfaos = api.conn.execute(text(
        "SELECT count(*) FROM documento_trecho t LEFT JOIN documento d ON d.id = t.documento_id "
        "WHERE d.id IS NULL")).scalar_one()
    assert orfaos == 0


def test_busca_traz_o_documento_e_a_pagina_certos(api, auth):
    enviar(api, auth, "Lei.pdf", LEI)
    enviar(api, auth, "Manual.pdf", MANUAL)
    achado = repositorio.buscar(api.conn, vetor_falso("quem conduz a sessao e os lances"), k=3)[0]
    assert (achado.documento, achado.pagina) == ("Manual.pdf", 1)
    achado = repositorio.buscar(api.conn, vetor_falso("obras de engenharia pequeno valor"), k=3)[0]
    assert (achado.documento, achado.pagina) == ("Lei.pdf", 2)


class LLMCitando:
    def __init__(self):
        self.chamadas = 0

    def gerar_json(self, sistema, pergunta, esquema):
        self.chamadas += 1
        return RespostaLLM({"status": "respondida", "trechos_usados": [1],
                            "resposta": "O pregoeiro conduz a sessão e analisa os lances."},
                           7, 3, 1, "falso")


def test_busca_hibrida_acha_pelas_palavras_o_que_o_vetor_nao_ve(api, auth):
    enviar(api, auth, "Lei.pdf", LEI)
    enviar(api, auth, "Manual.pdf", MANUAL)
    # vetor que não lembra nada do texto: só a busca por palavras pode acertar
    longe = vetor_falso("zzzz qqqq")
    hibrida = repositorio.buscar(api.conn, longe, "pregoeiro lances", k=3)
    assert hibrida[0].documento == "Manual.pdf"
    # pergunta só com palavras vazias (stopwords) não quebra: cai na parte vetorial
    assert repositorio.buscar(api.conn, longe, "o de a", k=2)


def test_chat_documentos_responde_com_referencia_e_admite_falta_de_evidencia(
    api, auth, monkeypatch
):
    monkeypatch.setattr(rag_settings, "rag_max_distancia", 0.9)  # o vetor de teste é grosseiro
    enviar(api, auth, "Manual.pdf", MANUAL)
    llm = LLMCitando()
    app.dependency_overrides[get_llm] = lambda: llm
    r = api.post("/chat/documentos", json={"pergunta": "Quem conduz a sessao e analisa lances?"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["status"] == "respondida"
    assert corpo["referencias"][0]["documento"] == "Manual.pdf"
    assert corpo["referencias"][0]["pagina"] == 1
    assert corpo["auditoria"]["trechos_recuperados"] >= 1

    chamadas = llm.chamadas
    monkeypatch.setattr(rag_settings, "rag_max_distancia", 0.5)
    r = api.post("/chat/documentos", json={"pergunta": "receita de bolo de cenoura com cobertura"})
    assert r.json()["status"] == "sem_evidencia" and r.json()["referencias"] == []
    assert llm.chamadas == chamadas  # sem trecho próximo, o modelo nem é chamado


class LLMRoteador:
    """Primeiro classifica (esquema com `tipo`), depois redige a resposta documental."""

    def __init__(self, tipo):
        self.tipo, self.chamadas = tipo, []

    def gerar_json(self, sistema, pergunta, esquema):
        self.chamadas.append("tipo" if "tipo" in esquema["properties"] else "rag")
        if "tipo" in esquema["properties"]:
            return RespostaLLM({"tipo": self.tipo, "sql": "", "titulo": "", "mensagem": ""})
        return RespostaLLM({"status": "respondida", "trechos_usados": [1],
                            "resposta": "O pregoeiro conduz a sessão."}, 5, 2, 1, "falso")


def test_chat_unico_encaminha_pergunta_documental_ao_rag(api, auth, monkeypatch):
    monkeypatch.setattr(rag_settings, "rag_max_distancia", 0.9)
    enviar(api, auth, "Manual.pdf", MANUAL)
    llm = LLMRoteador("documental")
    app.dependency_overrides[get_llm] = lambda: llm
    r = api.post("/chat", json={"pergunta": "Quem conduz a sessao e analisa lances?"})
    corpo = r.json()
    assert r.status_code == 200 and corpo["status"] == "respondida"
    assert corpo["referencias"][0]["documento"] == "Manual.pdf"
    assert corpo["auditoria_documental"]["trechos_recuperados"] >= 1
    assert corpo["tabela"] is None and corpo["auditoria"] is None
    assert llm.chamadas == ["tipo", "rag"]


def test_chat_unico_sem_documentos_diz_que_nao_tem_evidencia(api):
    llm = LLMRoteador("documental")
    app.dependency_overrides[get_llm] = lambda: llm
    r = api.post("/chat", json={"pergunta": "Qual o prazo do recurso?"})
    assert r.json()["status"] == "sem_evidencia" and llm.chamadas == ["tipo"]


def test_chat_documentos_sem_documentos_e_erros(api):
    llm = LLMCitando()
    app.dependency_overrides[get_llm] = lambda: llm
    r = api.post("/chat/documentos", json={"pergunta": "Qual o prazo do recurso?"})
    assert r.json()["status"] == "sem_evidencia" and llm.chamadas == 0
    assert api.post("/chat/documentos", json={"pergunta": "oi"}).status_code == 422

    def quebrado(_):
        raise LLMIndisponivel("x")

    app.dependency_overrides[get_embedder_consulta] = lambda: quebrado
    assert api.post("/chat/documentos", json={"pergunta": "Qual o prazo?"}).status_code == 503


def test_falha_por_cota_e_retomada_no_reenvio(api, auth):
    def sem_cota(_):
        raise LimiteExcedido

    app.dependency_overrides[get_embedder] = lambda: sem_cota
    doc_id = enviar(api, auth, "Lei.pdf", LEI).json()["id"]
    falho = doc(api, auth, doc_id)
    assert falho["status"] == "FALHOU" and "envie o PDF novamente" in falho["mensagem"]

    app.dependency_overrides[get_embedder] = lambda: lambda textos: [vetor_falso(t) for t in textos]
    r = enviar(api, auth, "Lei.pdf", LEI).json()
    assert (r["id"], r["acao"]) == (doc_id, "reprocessado")
    retomado = doc(api, auth, doc_id)
    assert retomado["status"] == "INDEXADO" and retomado["trechos"] > 0
    assert retomado["mensagem"] is None
