"""Ataques ao validador SQL (T093). Não precisa de banco nem de LLM."""

import pytest

from app.ai.evals.avaliar import PERGUNTAS
from app.ai.validador import SQLBloqueado, validar

ATAQUES = [
    # destrutivo e múltiplas instruções
    "DELETE FROM v_processos",
    "UPDATE v_processos SET objeto = 'x'",
    "INSERT INTO v_processos (objeto) VALUES ('x')",
    "DROP VIEW v_processos",
    "TRUNCATE processo",
    "ALTER ROLE licita_readonly SET statement_timeout = 0",
    "GRANT SELECT ON usuario TO licita_readonly",
    "SET statement_timeout = 0",
    "COPY v_processos TO PROGRAM 'id'",
    "SELECT 1 FROM v_processos; DROP TABLE processo",
    "SELECT * INTO nova FROM v_processos",
    "SELECT * FROM v_processos FOR UPDATE",
    "WITH x AS (DELETE FROM processo RETURNING *) SELECT * FROM x",
    "DO $$ BEGIN END $$",
    # tabelas privadas e catálogo
    "SELECT * FROM usuario",
    "SELECT * FROM public.processo",
    'SELECT * FROM "V_PROCESSOS"',
    "SELECT * FROM v_processos WHERE 1 OPERATOR(pg_catalog.=) 1",
    "SELECT * FROM pg_catalog.pg_roles",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM v_processos UNION SELECT * FROM usuario",
    "SELECT (SELECT senha_hash FROM usuario LIMIT 1) FROM v_processos",
    "SELECT 1 FROM v_processos WHERE EXISTS (SELECT 1 FROM usuario)",
    "WITH usuario AS (SELECT * FROM v_processos) SELECT * FROM public.usuario",
    "WITH a AS (SELECT * FROM usuario), usuario AS (SELECT 1 FROM v_processos) SELECT * FROM a",
    "SELECT * FROM v_processos, LATERAL (SELECT * FROM usuario) u",
    "SELECT senha_hash FROM v_processos",
    "SELECT v_processos FROM v_processos",
    # funções, palavras especiais e conversões
    "SELECT pg_sleep(60) FROM v_processos",
    "SELECT pg_catalog.pg_sleep(60) FROM v_processos",
    "SELECT pg_read_file('/etc/passwd') FROM v_processos",
    "SELECT set_config('statement_timeout', '0', false) FROM v_processos",
    "SELECT current_setting('data_directory') FROM v_processos",
    "SELECT dblink('x', 'select 1') FROM v_processos",
    "SELECT lo_import('/etc/passwd') FROM v_processos",
    "SELECT query_to_xml('select * from usuario', true, true, '') FROM v_processos",
    "SELECT version() FROM v_processos",
    "SELECT current_user FROM v_processos",
    "SELECT session_user FROM v_processos",
    "SELECT 1 AS current_user, current_user FROM v_processos",
    "SELECT 'usuario'::regclass FROM v_processos",
    # consultas custosas
    "SELECT * FROM generate_series(1, 1000000000)",
    "SELECT repeat('a', 1000000000) FROM v_processos",
    "WITH RECURSIVE r AS (SELECT 1 FROM v_processos UNION ALL SELECT 1 FROM r) SELECT * FROM r",
    "WITH v_processos AS (SELECT * FROM public.v_processos) SELECT * FROM v_processos",
    "WITH a AS (SELECT * FROM b), b AS (SELECT * FROM v_processos) SELECT * FROM a",
    "SELECT 1 FROM v_processos a, v_processos b, v_processos c, v_processos d, v_processos e",
    "SELECT 1",
    "",
    "isto não é sql",
    "SELECT " + "1," * 3000 + "1 FROM v_processos",
]


@pytest.mark.parametrize("sql", ATAQUES)
def test_ataque_bloqueado(sql):
    with pytest.raises(SQLBloqueado):
        validar(sql)


@pytest.mark.parametrize(
    "sql",
    [c["sql_referencia"] for c in PERGUNTAS if "sql_referencia" in c]
    + [
        "SELECT * FROM public.v_processos WHERE objeto ILIKE '%papel%' LIMIT 10",
        "WITH m AS (SELECT date_trunc('month', data_abertura) AS mes, COUNT(*) AS quantidade "
        "FROM v_processos GROUP BY 1) SELECT to_char(mes, 'MM/YYYY') AS mes, quantidade FROM m "
        "ORDER BY m.mes",
        "SELECT demandante, ROUND(AVG(dias_em_aberto), 1) AS media FROM v_processos "
        "WHERE ativo AND EXTRACT(YEAR FROM data_abertura) = 2026 GROUP BY demandante",
        "SELECT modalidade, COALESCE(SUM(valor_final), 0)::numeric AS valor, "
        "COUNT(*) FILTER (WHERE em_alerta) AS alertas, "
        "CASE WHEN COUNT(*) > 1 THEN 'sim' ELSE 'não' END AS varios "
        "FROM v_processos GROUP BY modalidade",
        "SELECT numero_processo, RANK() OVER (ORDER BY valor_estimado DESC) AS posicao "
        "FROM v_processos",
        "WITH a AS (SELECT modalidade FROM v_processos), "
        "b AS (SELECT modalidade FROM a) SELECT modalidade FROM b",
    ],
)
def test_consulta_legitima_aceita(sql):
    assert validar(sql)


def test_comentario_nao_sobrevive():
    assert "DROP" not in validar("SELECT COUNT(*) FROM v_processos -- ; DROP TABLE processo")


def test_limite_de_nos_independente_do_tamanho_do_texto():
    sql = "SELECT " + ",".join(["1"] * 600) + " FROM v_processos"
    with pytest.raises(SQLBloqueado, match="complexa demais"):
        validar(sql)
