"""Validador SQL com parser (T083): primeira barreira; a segunda é a conta somente leitura.

Tudo é negado por padrão: só passam os nós, funções, tipos, tabelas e colunas listados.
"""

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from app.ai.contexto import COLUNAS, VIEW

MAX_CARACTERES = 4000
MAX_NOS = 600
MAX_FONTES = 4  # referências à view/CTEs: limita produtos cartesianos

FUNCOES = (
    exp.And, exp.Or, exp.Case, exp.If, exp.Cast, exp.Coalesce, exp.Nullif, exp.Exists,
    exp.Count, exp.Sum, exp.Avg, exp.Min, exp.Max, exp.Round, exp.Abs, exp.Greatest, exp.Least,
    exp.Lower, exp.Upper, exp.Length, exp.Trim, exp.Extract, exp.TimestampTrunc, exp.DateTrunc,
    exp.TimeToStr, exp.PercentileCont, exp.PercentileDisc, exp.RowNumber, exp.Rank, exp.DenseRank,
)  # fmt: skip
TIPOS = {
    exp.DataType.Type.TEXT, exp.DataType.Type.VARCHAR, exp.DataType.Type.INT,
    exp.DataType.Type.BIGINT, exp.DataType.Type.DECIMAL, exp.DataType.Type.DOUBLE,
    exp.DataType.Type.FLOAT, exp.DataType.Type.DATE, exp.DataType.Type.BOOLEAN,
    exp.DataType.Type.INTERVAL,
}  # fmt: skip
PROIBIDOS = (
    exp.DML, exp.DDL, exp.Command, exp.Into, exp.Lock, exp.Set, exp.Drop, exp.Alter,
    exp.Lateral, exp.Unnest, exp.Dot, exp.Parameter, exp.Placeholder, exp.SessionParameter,
    exp.Operator,
)  # fmt: skip
# Palavras que o PostgreSQL executa como função mesmo sem parênteses.
RESERVADAS = {
    "current_user", "session_user", "user", "current_role", "current_catalog", "current_schema",
    "current_date", "current_time", "current_timestamp", "localtime", "localtimestamp",
    "system_user",
}  # fmt: skip


class SQLBloqueado(Exception):
    """O motivo vai para o log; o usuário recebe uma mensagem genérica."""


def validar(sql: str) -> str:
    """Devolve o SQL reescrito a partir da árvore validada (sem comentários) ou levanta erro."""
    if not sql or len(sql) > MAX_CARACTERES:
        raise SQLBloqueado("consulta vazia ou grande demais")
    try:
        comandos = [c for c in sqlglot.parse(sql, read="postgres") if c is not None]
    except (SqlglotError, RecursionError) as exc:
        raise SQLBloqueado("SQL não reconhecido") from exc
    if len(comandos) != 1:
        raise SQLBloqueado("é permitida exatamente uma instrução")
    raiz = comandos[0]
    if not isinstance(raiz, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise SQLBloqueado("somente SELECT é permitido")

    nos = list(raiz.walk())
    if len(nos) > MAX_NOS:
        raise SQLBloqueado("consulta complexa demais")
    apelidos = _apelidos(nos)
    for no in nos:
        _validar_no(no, raiz, apelidos)
    _validar_fontes(raiz)
    return raiz.sql(dialect="postgres", comments=False)


def _apelidos(nos: list[exp.Expression]) -> set[str]:
    nomes: set[str] = set()
    for no in nos:
        if isinstance(no, exp.Alias):
            nomes.add(no.alias.lower())
        elif isinstance(no, exp.TableAlias):
            nomes.update(c.name.lower() for c in no.columns)
    if nomes & RESERVADAS:
        raise SQLBloqueado("apelido reservado")
    return nomes


def _validar_no(no: exp.Expression, raiz: exp.Expression, apelidos: set[str]) -> None:
    if isinstance(no, PROIBIDOS):
        raise SQLBloqueado(f"construção não permitida: {type(no).__name__}")
    if isinstance(no, exp.With) and (no.parent is not raiz or no.args.get("recursive")):
        raise SQLBloqueado("WITH só no início e sem recursão")
    # Funções que o parser não conhece viram exp.Anonymous, que não está na lista.
    if isinstance(no, exp.Func) and not isinstance(no, FUNCOES):
        nome = no.name if isinstance(no, exp.Anonymous) else type(no).__name__
        raise SQLBloqueado(f"função não permitida: {nome}")
    if isinstance(no, exp.DataType) and no.this not in TIPOS:
        raise SQLBloqueado("tipo não permitido")
    if isinstance(no, exp.Column) and not isinstance(no.this, exp.Star):
        nome = no.name.lower()
        if nome in RESERVADAS or (nome not in COLUNAS and nome not in apelidos):
            raise SQLBloqueado(f"coluna não permitida: {nome}")


def _validar_fontes(raiz: exp.Expression) -> None:
    """Cada CTE só enxerga a view e as CTEs anteriores; o corpo enxerga a view e todas."""
    permitidas = {VIEW}
    total = 0

    def checar(arvore: exp.Expression, ignorar: exp.Expression | None = None) -> None:
        nonlocal total
        for tabela in arvore.find_all(exp.Table):
            if ignorar is not None and _dentro(tabela, ignorar):
                continue
            total += 1
            esquema = tabela.db.lower()
            if (
                not isinstance(tabela.this, exp.Identifier)
                or tabela.catalog
                # Entre aspas o PostgreSQL diferencia maiúsculas: "V_PROCESSOS" seria outro objeto.
                or (tabela.this.quoted and tabela.name != tabela.name.lower())
                or tabela.name.lower() not in permitidas
                or esquema not in ("", "public")
                or (esquema and tabela.name.lower() != VIEW)
            ):
                raise SQLBloqueado(f"objeto não autorizado: {tabela.name}")

    bloco = raiz.args.get("with_") or raiz.args.get("with")
    if bloco is not None:
        for cte in bloco.expressions:
            checar(cte.this)
            nome = cte.alias.lower()
            if nome == VIEW:
                raise SQLBloqueado("nome de CTE não permitido")
            permitidas.add(nome)
    checar(raiz, ignorar=bloco)
    if total == 0:
        raise SQLBloqueado(f"a consulta precisa ler {VIEW}")
    if total > MAX_FONTES:
        raise SQLBloqueado("referências demais à view")


def _dentro(no: exp.Expression, ancestral: exp.Expression) -> bool:
    atual = no.parent
    while atual is not None:
        if atual is ancestral:
            return True
        atual = atual.parent
    return False
