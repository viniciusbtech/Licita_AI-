"""Importação idempotente: valida, insere/atualiza/ignora e registra o lote."""
import logging
from dataclasses import dataclass

from sqlalchemy import Connection, text

from app.etl.reader import ler_arquivo
from app.etl.validate import validar_linha

log = logging.getLogger("licita.etl")

COLUNAS = [
    "modalidade", "numero_processo", "objeto", "demandante", "tipo", "valor_estimado",
    "valor_final", "situacao", "setor_atual", "data_abertura", "data_publicacao",
    "data_entrada_etapa", "data_ultima_movimentacao", "data_encerramento", "natureza_dados",
]


@dataclass
class Resultado:
    lote_id: int
    linhas_lidas: int
    inseridos: int
    atualizados: int
    ignorados: int
    com_erro: int


def importar(conn: Connection, nome: str, conteudo: bytes, origem: str,
             usuario_id: int | None = None) -> Resultado:
    ext = nome.rsplit(".", 1)[-1].upper()
    lote_id = conn.execute(
        text("INSERT INTO lote_importacao (origem, arquivo, usuario_id) "
             "VALUES (:o, :a, :u) RETURNING id"),
        {"o": origem or ext, "a": nome, "u": usuario_id},
    ).scalar_one()

    try:
        linhas = ler_arquivo(nome, conteudo)
    except ValueError as exc:
        conn.execute(text("UPDATE lote_importacao SET status='FALHOU', finalizado_em=now() "
                          "WHERE id=:i"), {"i": lote_id})
        conn.execute(text("INSERT INTO erro_importacao (lote_id, linha, mensagem) "
                          "VALUES (:l, 0, :m)"), {"l": lote_id, "m": str(exc)})
        log.warning("importação recusada", extra={"lote_id": lote_id, "origem_dados": origem})
        raise

    ins = atu = ign = err = 0
    select_cols = ", ".join(COLUNAS)
    for n, linha in enumerate(linhas, start=2):  # linha 1 = cabeçalho
        reg, erros = validar_linha(linha)
        if erros:
            err += 1
            for campo, msg, bruto in erros:
                conn.execute(
                    text("INSERT INTO erro_importacao "
                         "(lote_id, linha, campo, mensagem, valor_bruto)"
                         " VALUES (:l, :n, :c, :m, :v)"),
                    {"l": lote_id, "n": n, "c": campo, "m": msg, "v": bruto},
                )
            continue
        atual = conn.execute(
            text(f"SELECT {select_cols} FROM processo "
                 "WHERE modalidade=:modalidade AND numero_processo=:numero_processo"),
            reg,
        ).mappings().first()
        if atual is None:
            conn.execute(
                text(f"INSERT INTO processo ({select_cols}, lote_id) "
                     f"VALUES ({', '.join(':' + c for c in COLUNAS)}, :lote_id)"),
                {**reg, "lote_id": lote_id},
            )
            ins += 1
        elif dict(atual) == reg:
            ign += 1
        else:
            sets = ", ".join(f"{c}=:{c}" for c in COLUNAS)
            conn.execute(
                text(f"UPDATE processo SET {sets}, lote_id=:lote_id, atualizado_em=now() "
                     "WHERE modalidade=:modalidade AND numero_processo=:numero_processo"),
                {**reg, "lote_id": lote_id},
            )
            atu += 1

    conn.execute(
        text("UPDATE lote_importacao SET status='CONCLUIDO', finalizado_em=now(), "
             "linhas_lidas=:t, inseridos=:i, atualizados=:a, ignorados=:g, com_erro=:e "
             "WHERE id=:id"),
        {"t": len(linhas), "i": ins, "a": atu, "g": ign, "e": err, "id": lote_id},
    )
    log.info("importação concluída", extra={
        "lote_id": lote_id, "origem_dados": origem, "linhas_lidas": len(linhas),
        "inseridos": ins, "atualizados": atu, "ignorados": ign, "com_erro": err,
    })
    return Resultado(lote_id, len(linhas), ins, atu, ign, err)
