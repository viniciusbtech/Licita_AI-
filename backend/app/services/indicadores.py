from datetime import date, timedelta

from sqlalchemy import Connection, text

from app.services.filtros import GRUPOS, Filtros

DISTRIBUICOES = {
    "modalidade": "modalidade", "situacao": "situacao", "tipo": "tipo",
    "demandante": "demandante", "grupo": "grupo_situacao", "setor": "setor_atual",
    "forma_contratacao": "forma_contratacao",
}


def referencia(conn: Connection) -> tuple[date, int]:
    """(data de referência, dias do alerta) — mesma regra da view v_processos."""
    r = conn.execute(text(
        "SELECT COALESCE((SELECT valor::date FROM configuracao WHERE chave='data_base'),"
        " (now() AT TIME ZONE 'America/Sao_Paulo')::date) AS hoje,"
        " COALESCE((SELECT valor::int FROM configuracao WHERE chave='alerta_dias'), 15) AS dias"
    )).one()
    return r.hoje, r.dias


def _num(v) -> float | None:
    return None if v is None else round(float(v), 1)


def kpis(conn: Connection, f: Filtros) -> dict:
    where, par = f.where()
    r = conn.execute(text(f"""
        SELECT
          count(*) AS total,
          count(*) FILTER (WHERE ativo) AS ativos,
          COALESCE(sum(valor_estimado), 0) AS valor_total,
          COALESCE(sum(valor_estimado) FILTER (WHERE ativo), 0) AS valor_ativos,
          COALESCE(sum(valor_final), 0) AS valor_final,
          count(*) FILTER (WHERE valor_estimado IS NULL) AS sem_valor,
          avg(dias_em_aberto) FILTER (WHERE ativo) AS media_aberto,
          percentile_cont(0.5) WITHIN GROUP (ORDER BY dias_em_aberto)
              FILTER (WHERE ativo) AS mediana_aberto,
          avg(dias_tramitacao) AS media_tramitacao,
          percentile_cont(0.5) WITHIN GROUP (ORDER BY dias_tramitacao) AS mediana_tramitacao,
          count(*) FILTER (WHERE em_alerta) AS em_alerta,
          count(*) FILTER (WHERE ativo AND data_ultima_movimentacao IS NULL) AS sem_mov
        FROM v_processos{where}"""), par).one()
    grupos = dict.fromkeys(GRUPOS, 0)
    for g, n in conn.execute(
        text(f"SELECT grupo_situacao, count(*) FROM v_processos{where} GROUP BY 1"), par
    ):
        grupos[g] = n
    hoje, dias = referencia(conn)
    return {
        "total_processos": r.total, "ativos": r.ativos,
        "valor_total_estimado": r.valor_total, "valor_ativos": r.valor_ativos,
        "valor_final_total": r.valor_final,
        "tempo_medio_em_aberto_dias": _num(r.media_aberto),
        "mediana_em_aberto_dias": _num(r.mediana_aberto),
        "tempo_medio_tramitacao_dias": _num(r.media_tramitacao),
        "mediana_tramitacao_dias": _num(r.mediana_tramitacao),
        "em_alerta": r.em_alerta, "alerta_dias": dias, "data_referencia": hoje,
        "por_grupo": grupos, "sem_valor_estimado": r.sem_valor,
        "ativos_sem_movimentacao": r.sem_mov,
    }


def distribuicao(conn: Connection, f: Filtros, por: str) -> dict:
    col = DISTRIBUICOES[por]  # chave validada pelo roteador
    where, par = f.where()
    linhas = conn.execute(text(
        f"SELECT {col} AS chave, count(*) AS quantidade, "
        f"COALESCE(sum(valor_estimado), 0) AS valor_estimado "
        f"FROM v_processos{where} GROUP BY 1 ORDER BY 2 DESC, 1"), par).mappings().all()
    return {"por": por, "itens": [dict(x) for x in linhas]}


def _mes_seguinte(d: date) -> date:
    return (d.replace(day=1) + timedelta(days=32)).replace(day=1)


def evolucao_mensal(conn: Connection, f: Filtros) -> dict:
    where, par = f.where()
    linhas = conn.execute(text(
        "SELECT date_trunc('month', data_abertura)::date AS mes, count(*) AS quantidade, "
        "COALESCE(sum(valor_estimado), 0) AS valor_estimado "
        f"FROM v_processos{where} GROUP BY 1 ORDER BY 1"), par).all()
    if not linhas:
        return {"itens": []}
    por_mes = {r.mes: r for r in linhas}
    itens, mes = [], linhas[0].mes
    while mes <= linhas[-1].mes:  # meses sem processos aparecem com zero
        r = por_mes.get(mes)
        itens.append({"mes": mes.strftime("%Y-%m"), "quantidade": r.quantidade if r else 0,
                      "valor_estimado": r.valor_estimado if r else 0})
        mes = _mes_seguinte(mes)
    return {"itens": itens}


def etapas(conn: Connection, f: Filtros) -> dict:
    """Permanência na etapa ATUAL dos processos ativos (não há histórico de transições)."""
    hoje, _ = referencia(conn)
    where, par = f.where()
    ativos = (where + " AND ativo") if where else " WHERE ativo"
    linhas = conn.execute(text(
        "SELECT situacao, setor_atual, count(*) AS quantidade, "
        "avg(:hoje - data_entrada_etapa) AS media, max(:hoje - data_entrada_etapa) AS maximo, "
        "count(*) FILTER (WHERE em_alerta) AS em_alerta "
        f"FROM v_processos{ativos} GROUP BY 1, 2 ORDER BY 3 DESC, 1"),
        {**par, "hoje": hoje}).all()
    return {"data_referencia": hoje, "itens": [
        {"situacao": r.situacao, "setor_atual": r.setor_atual, "quantidade": r.quantidade,
         "dias_medios_na_etapa": _num(r.media), "dias_maximo_na_etapa": r.maximo,
         "em_alerta": r.em_alerta} for r in linhas]}


def opcoes(conn: Connection) -> dict:
    def col(nome: str) -> list[str]:
        return list(conn.execute(
            text(f"SELECT DISTINCT {nome} FROM v_processos ORDER BY 1")).scalars())

    hoje, dias = referencia(conn)
    per = conn.execute(text(
        "SELECT min(data_abertura) AS i, max(data_abertura) AS f, count(*) AS n "
        "FROM v_processos")).one()
    sit = conn.execute(text(
        "SELECT DISTINCT situacao, grupo_situacao FROM v_processos ORDER BY 2, 1")).all()
    ultima = conn.execute(text(
        "SELECT max(finalizado_em) FROM lote_importacao WHERE status='CONCLUIDO'")).scalar_one()
    return {
        "modalidades": col("modalidade"),
        "situacoes": [{"situacao": s, "grupo": g} for s, g in sit],
        "grupos": col("grupo_situacao"), "tipos": col("tipo"),
        "demandantes": col("demandante"), "setores": col("setor_atual"),
        "periodo": {"inicio": per.i, "fim": per.f}, "total_geral": per.n,
        "ultima_atualizacao": ultima, "data_referencia": hoje, "alerta_dias": dias,
    }
