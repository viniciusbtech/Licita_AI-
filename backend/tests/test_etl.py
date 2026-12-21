import os
import uuid
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import Workbook
from sqlalchemy import create_engine, text

from app.etl.loader import importar
from app.etl.reader import ArquivoInvalido, ler_arquivo
from app.etl.validate import validar_linha

CAB = ("modalidade;numero_processo;objeto;demandante;tipo;data_abertura;"
       "situacao;setor_atual;valor_estimado")


def csv(*linhas: str, cab: str = CAB) -> bytes:
    return ("\n".join([cab, *linhas]) + "\n").encode("utf-8")


OK = "Pregão;T-1/2026;Objeto;unidade a;BENS;2026-01-10;PGF;PGF;R$ 1.000,00"


def test_reader_aliases_e_delimitador():
    conteudo = "Processo,Modalidade,Descrição,Unidade Requisitante,Tipo,Abertura,Status,Setor\n" \
               "T-1,Pregao,x,U,Bens,10/01/2026,PGF,PGF\n".encode()
    linhas = ler_arquivo("a.csv", conteudo)
    assert linhas[0]["numero_processo"] == "T-1"
    assert linhas[0]["demandante"] == "U"


def test_reader_coluna_ausente_e_vazio():
    with pytest.raises(ArquivoInvalido, match="obrigatórias"):
        ler_arquivo("a.csv", csv(OK, cab="modalidade;numero_processo"))
    with pytest.raises(ArquivoInvalido, match="vazio"):
        ler_arquivo("a.csv", b"")
    with pytest.raises(ArquivoInvalido, match="sem linhas"):
        ler_arquivo("a.csv", (CAB + "\n").encode())
    with pytest.raises(ArquivoInvalido, match="extensão"):
        ler_arquivo("a.txt", b"x")


def test_validar_linha_erros():
    base = dict(zip(CAB.split(";"), OK.split(";"), strict=True))
    reg, erros = validar_linha(base)
    assert not erros and reg["demandante"] == "UNIDADE A"
    _, erros = validar_linha({**base, "data_abertura": "31/02/2026"})
    assert erros[0][0] == "data_abertura"
    _, erros = validar_linha({**base, "objeto": ""})
    assert erros[0][1] == "campo obrigatório vazio"
    _, erros = validar_linha({**base, "valor_estimado": "-5"})
    assert erros[0][1] == "valor negativo"


@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp1252"])
def test_reader_csv_codificacoes(encoding):
    conteudo = f"{CAB}\n{OK}\n".encode(encoding)
    registro, erros = validar_linha(ler_arquivo("a.csv", conteudo)[0])
    assert erros == []
    assert registro["modalidade"] == "Pregão"
    assert registro["valor_estimado"] == Decimal("1000.00")


def test_reader_xlsx_com_datas_e_valores_nativos():
    wb = Workbook()
    aba = wb.active
    aba.append(CAB.split(";") + ["valor_final", "natureza_dados"])
    aba.append(["Dispensa", "D-1", "Objeto", "Unidade A", "Serviços",
                datetime(2026, 1, 10), "PGF", "PGF", 1250.75, 0, "SINTÉTICO"])
    aba.append([None] * 11)
    buffer = BytesIO()
    wb.save(buffer)
    wb.close()

    linhas = ler_arquivo("a.XLSX", buffer.getvalue())
    assert len(linhas) == 1
    registro, erros = validar_linha(linhas[0])
    assert erros == []
    assert registro["data_abertura"] == date(2026, 1, 10)
    assert registro["valor_estimado"] == Decimal("1250.75")
    assert registro["valor_final"] == Decimal("0.00")
    assert registro["tipo"] == "SERVIÇOS"
    assert registro["natureza_dados"] == "SINTÉTICO"


def test_validar_linha_preserva_ausencias_e_situacao_desconhecida():
    base = dict(zip(CAB.split(";"), OK.split(";"), strict=True))
    registro, erros = validar_linha({**base, "valor_estimado": "", "situacao": "nova etapa"})
    assert erros == []
    assert registro["situacao"] == "NOVA ETAPA"
    assert registro["natureza_dados"] == "REAL"
    for campo in ("valor_estimado", "valor_final", "data_publicacao", "data_entrada_etapa",
                  "data_ultima_movimentacao", "data_encerramento"):
        assert registro[campo] is None


def test_validar_linha_acumula_erros_de_consistencia():
    base = dict(zip(CAB.split(";"), OK.split(";"), strict=True))
    registro, erros = validar_linha({
        **base,
        "modalidade": "inválida",
        "tipo": "inválido",
        "valor_final": "-1",
        "data_ultima_movimentacao": "09/01/2026",
        "data_encerramento": "09/01/2026",
    })
    assert registro is None
    assert {campo for campo, _, _ in erros} == {
        "modalidade", "tipo", "valor_final", "data_ultima_movimentacao", "data_encerramento",
    }
    assert ("data_encerramento", "anterior à data de abertura", "2026-01-09") in erros


@pytest.fixture()
def conn():
    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.connect() as c:
        tx = c.begin()
        c.execute(text("DELETE FROM processo"))  # isolado: desfeito no rollback
        yield c
        tx.rollback()


def _n(conn):
    return conn.execute(text("SELECT count(*) FROM processo")).scalar_one()


@pytest.mark.integration
def test_importacao_repetida_nao_duplica(conn):
    dados = csv(OK, OK.replace("T-1", "T-2"))
    r1 = importar(conn, "a.csv", dados, "CSV")
    r2 = importar(conn, "a.csv", dados, "CSV")
    assert (r1.inseridos, r1.com_erro) == (2, 0)
    assert (r2.inseridos, r2.ignorados) == (0, 2)
    assert _n(conn) == 2


@pytest.mark.integration
def test_atualizacao_de_processo_existente(conn):
    importar(conn, "a.csv", csv(OK), "CSV")
    r = importar(conn, "a.csv", csv(OK.replace("PGF;PGF", "EDITAL;CCL")), "CSV")
    assert r.atualizados == 1
    sit = conn.execute(text("SELECT situacao FROM processo")).scalar_one()
    assert sit == "EDITAL"


@pytest.mark.integration
def test_erro_parcial_preserva_linhas_validas(conn):
    ruim = OK.replace("T-1", "T-9").replace("2026-01-10", "31/02/2026")
    r = importar(conn, "a.csv", csv(OK, ruim), "CSV")
    assert (r.inseridos, r.com_erro) == (1, 1)
    erro = conn.execute(text("SELECT linha, campo FROM erro_importacao WHERE lote_id=:l"),
                        {"l": r.lote_id}).one()
    assert tuple(erro) == (3, "data_abertura")


@pytest.mark.integration
def test_arquivo_vazio_registra_lote_falho(conn):
    with pytest.raises(ArquivoInvalido):
        importar(conn, f"{uuid.uuid4().hex}.csv", b"", "CSV")
    sql = text("SELECT status FROM lote_importacao ORDER BY id DESC LIMIT 1")
    st = conn.execute(sql).scalar_one()
    assert st == "FALHOU"
