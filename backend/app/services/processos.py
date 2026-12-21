from collections.abc import Iterator

from sqlalchemy import Connection, text

from app.services.filtros import Filtros

COLUNAS = (
    "numero_processo, modalidade, forma_contratacao, objeto, demandante, tipo, valor_estimado, "
    "valor_final, situacao, grupo_situacao, ativo, setor_atual, data_abertura, data_publicacao, "
    "data_entrada_etapa, data_ultima_movimentacao, data_encerramento, dias_em_aberto, "
    "dias_sem_movimentacao, em_alerta, dias_tramitacao, natureza_dados"
)
# Whitelist: o nome da coluna de ordenação nunca vem direto do usuário.
ORDENAVEIS = {
    "numero_processo", "modalidade", "demandante", "situacao", "valor_estimado",
    "data_abertura", "data_ultima_movimentacao", "dias_sem_movimentacao", "dias_em_aberto",
}


def _order_by(ordenar_por: str, ordem: str) -> str:
    col = ordenar_por if ordenar_por in ORDENAVEIS else "data_abertura"
    sentido = "ASC" if ordem.lower() == "asc" else "DESC"
    # NULLS LAST + desempate estável para a paginação não repetir nem pular linhas
    return f" ORDER BY {col} {sentido} NULLS LAST, modalidade, numero_processo"


def listar(conn: Connection, f: Filtros, pagina: int, tamanho: int,
           ordenar_por: str, ordem: str) -> tuple[int, list[dict]]:
    where, par = f.where()
    total = conn.execute(text(f"SELECT count(*) FROM v_processos{where}"), par).scalar_one()
    linhas = conn.execute(
        text(f"SELECT {COLUNAS} FROM v_processos{where}{_order_by(ordenar_por, ordem)} "
             "LIMIT :limite OFFSET :deslocamento"),
        {**par, "limite": tamanho, "deslocamento": (pagina - 1) * tamanho},
    ).mappings().all()
    return total, [dict(r) for r in linhas]


def obter(conn: Connection, modalidade: str, numero: str) -> dict | None:
    r = conn.execute(
        text(f"SELECT {COLUNAS} FROM v_processos "
             "WHERE modalidade=:m AND numero_processo=:n"), {"m": modalidade, "n": numero},
    ).mappings().first()
    return dict(r) if r else None


def iterar_para_exportacao(conn: Connection, f: Filtros, limite: int,
                           ordenar_por: str, ordem: str) -> Iterator[dict]:
    where, par = f.where()
    resultado = conn.execute(
        text(f"SELECT {COLUNAS} FROM v_processos{where}{_order_by(ordenar_por, ordem)} "
             "LIMIT :limite"), {**par, "limite": limite},
    ).mappings()
    for r in resultado:
        yield dict(r)
