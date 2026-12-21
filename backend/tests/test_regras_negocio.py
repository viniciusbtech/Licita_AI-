from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from sqlalchemy import Connection

from app.csvsafe import seguro_csv
from app.services.filtros import MAX_ITENS, Filtros, filtros_dep
from app.services.indicadores import evolucao_mensal, kpis
from app.services.processos import _order_by


def filtros(**parametros):
    padrao = dict.fromkeys(Filtros.__dataclass_fields__)
    return filtros_dep(**{**padrao, **parametros})


def test_filtros_normalizam_e_combinam_parametros():
    inicio = date(2026, 1, 1)
    fim = date(2026, 12, 31)
    f = filtros(data_inicio=inicio, data_fim=fim, modalidade=["pregao", " DISPENSA "],
                grupo=["em_andamento"], demandante=[" unidade a "], tipo=["servicos"],
                situacao=[" pgf "], ativo=False, em_alerta=True)
    where, params = f.where()
    assert params == {
        "data_inicio": inicio, "data_fim": fim, "modalidade": ["Pregão", "Dispensa"],
        "grupo_situacao": ["EM_ANDAMENTO"], "demandante": ["UNIDADE A"], "tipo": ["SERVIÇOS"],
        "situacao": ["PGF"], "ativo": False, "em_alerta": True,
    }
    assert where == (
        " WHERE data_abertura >= :data_inicio AND data_abertura <= :data_fim"
        " AND modalidade = ANY(:modalidade) AND situacao = ANY(:situacao)"
        " AND grupo_situacao = ANY(:grupo_situacao) AND demandante = ANY(:demandante)"
        " AND tipo = ANY(:tipo) AND ativo = :ativo AND em_alerta = :em_alerta"
    )


def test_filtros_vazios_e_busca_literal_parametrizada():
    assert filtros().where() == ("", {})
    busca = r"100%_\'; DROP TABLE processo; --"
    where, params = filtros(busca=busca).where()
    assert busca not in where
    assert where.count("ILIKE :q") == 3
    assert params == {"q": r"%100\%\_\\'; DROP TABLE processo; --%"}


@pytest.mark.parametrize("parametros", [
    {"data_inicio": date(2026, 2, 1), "data_fim": date(2026, 1, 1)},
    {"modalidade": ["Concorrência"]},
    {"tipo": ["inválido"]},
    {"grupo": ["inválido"]},
    {"demandante": ["U"] * (MAX_ITENS + 1)},
])
def test_filtros_invalidos(parametros):
    with pytest.raises(HTTPException) as exc:
        filtros(**parametros)
    assert exc.value.status_code == 422


def test_ordenacao_estavel_com_coluna_permitida():
    assert _order_by("valor_estimado", "asc") == (
        " ORDER BY valor_estimado ASC NULLS LAST, modalidade, numero_processo"
    )
    assert _order_by("senha_hash; DROP TABLE usuario", "asc; DROP TABLE usuario") == (
        " ORDER BY data_abertura DESC NULLS LAST, modalidade, numero_processo"
    )


def test_evolucao_mensal_preenche_lacunas_na_virada_do_ano():
    conn = Mock(spec=Connection)
    conn.execute.return_value.all.return_value = [
        SimpleNamespace(mes=date(2025, 12, 1), quantidade=2, valor_estimado=Decimal("12.50")),
        SimpleNamespace(mes=date(2026, 2, 1), quantidade=1, valor_estimado=Decimal("0.00")),
    ]
    assert evolucao_mensal(conn, Filtros()) == {"itens": [
        {"mes": "2025-12", "quantidade": 2, "valor_estimado": Decimal("12.50")},
        {"mes": "2026-01", "quantidade": 0, "valor_estimado": 0},
        {"mes": "2026-02", "quantidade": 1, "valor_estimado": Decimal("0.00")},
    ]}


def test_evolucao_mensal_sem_processos():
    conn = Mock(spec=Connection)
    conn.execute.return_value.all.return_value = []
    assert evolucao_mensal(conn, Filtros()) == {"itens": []}


def test_kpis_preservam_zero_ausencia_e_grupos_sem_processos():
    conn = Mock(spec=Connection)
    agregado = Mock()
    agregado.one.return_value = SimpleNamespace(
        total=1, ativos=1, valor_total=Decimal("0.00"), valor_ativos=Decimal("0.00"),
        valor_final=Decimal("0.00"), sem_valor=0, media_aberto=Decimal("12.345"),
        mediana_aberto=0, media_tramitacao=None, mediana_tramitacao=None, em_alerta=0, sem_mov=1,
    )
    referencia = Mock()
    referencia.one.return_value = SimpleNamespace(hoje=date(2026, 12, 1), dias=15)
    conn.execute.side_effect = [agregado, [("EM_ANDAMENTO", 1)], referencia]

    resultado = kpis(conn, Filtros())
    assert resultado["valor_total_estimado"] == Decimal("0.00")
    assert resultado["tempo_medio_em_aberto_dias"] == 12.3
    assert resultado["mediana_em_aberto_dias"] == 0.0
    assert resultado["tempo_medio_tramitacao_dias"] is None
    assert resultado["mediana_tramitacao_dias"] is None
    assert resultado["ativos_sem_movimentacao"] == 1
    assert resultado["por_grupo"] == {
        "EM_ANDAMENTO": 1, "HOMOLOGADO": 0, "CONCLUIDO": 0,
        "DESERTO": 0, "ARQUIVADO": 0, "DESCONHECIDO": 0,
    }


@pytest.mark.parametrize("valor,esperado", [
    ("=1+1", "'=1+1"), ("+123", "'+123"), ("-1", "'-1"), ("@A1", "'@A1"),
    ("\t=x", "'\t=x"), ("\r=x", "'\r=x"), (None, ""), (0, "0"), ("P-1", "P-1"),
])
def test_exportacao_csv_segura(valor, esperado):
    assert seguro_csv(valor) == esperado
