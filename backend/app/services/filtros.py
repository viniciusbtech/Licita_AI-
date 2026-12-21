"""Filtros comuns de processos: validação e montagem segura do WHERE (sempre parametrizado)."""
from dataclasses import dataclass, field
from datetime import date

from fastapi import HTTPException, Query

from app.etl import parsing as p

GRUPOS = ("EM_ANDAMENTO", "HOMOLOGADO", "CONCLUIDO", "DESERTO", "ARQUIVADO", "DESCONHECIDO")
MAX_ITENS = 20


@dataclass
class Filtros:
    data_inicio: date | None = None
    data_fim: date | None = None
    modalidade: list[str] = field(default_factory=list)
    situacao: list[str] = field(default_factory=list)
    grupo: list[str] = field(default_factory=list)
    demandante: list[str] = field(default_factory=list)
    tipo: list[str] = field(default_factory=list)
    busca: str | None = None
    ativo: bool | None = None
    em_alerta: bool | None = None

    def where(self) -> tuple[str, dict]:
        cond: list[str] = []
        par: dict = {}
        if self.data_inicio:
            cond.append("data_abertura >= :data_inicio")
            par["data_inicio"] = self.data_inicio
        if self.data_fim:
            cond.append("data_abertura <= :data_fim")
            par["data_fim"] = self.data_fim
        for campo in ("modalidade", "situacao", "grupo_situacao", "demandante", "tipo"):
            valores = getattr(self, "grupo" if campo == "grupo_situacao" else campo)
            if valores:
                cond.append(f"{campo} = ANY(:{campo})")  # campo vem de lista fixa, não do usuário
                par[campo] = valores
        if self.busca:
            q = self.busca.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            cond.append("(numero_processo ILIKE :q ESCAPE '\\' OR objeto ILIKE :q ESCAPE '\\' "
                        "OR demandante ILIKE :q ESCAPE '\\')")
            par["q"] = f"%{q}%"
        if self.ativo is not None:
            cond.append("ativo = :ativo")
            par["ativo"] = self.ativo
        if self.em_alerta is not None:
            cond.append("em_alerta = :em_alerta")
            par["em_alerta"] = self.em_alerta
        return (" WHERE " + " AND ".join(cond)) if cond else "", par


def _limitar(nome: str, valores: list[str] | None) -> list[str]:
    valores = valores or []
    if len(valores) > MAX_ITENS:
        raise HTTPException(422, f"'{nome}' aceita no máximo {MAX_ITENS} valores")
    return valores


def filtros_dep(
    data_inicio: date | None = Query(None, description="Abertura a partir de (AAAA-MM-DD)"),
    data_fim: date | None = Query(None, description="Abertura até (AAAA-MM-DD)"),
    modalidade: list[str] | None = Query(None, description="Pregão, Dispensa, Inexigibilidade"),
    situacao: list[str] | None = Query(None),
    grupo: list[str] | None = Query(None, description="EM_ANDAMENTO, HOMOLOGADO, CONCLUIDO, ..."),
    demandante: list[str] | None = Query(None),
    tipo: list[str] | None = Query(None, description="BENS ou SERVIÇOS"),
    busca: str | None = Query(None, max_length=100, description="Número, objeto ou demandante"),
    ativo: bool | None = Query(None),
    em_alerta: bool | None = Query(None),
) -> Filtros:
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(422, "data_inicio não pode ser posterior a data_fim")
    try:
        mods = [p.norm_modalidade(m) for m in _limitar("modalidade", modalidade)]
        tipos = [p.norm_tipo(t) for t in _limitar("tipo", tipo)]
    except p.ValorInvalido as exc:
        raise HTTPException(422, str(exc)) from exc
    grupos = [g.strip().upper() for g in _limitar("grupo", grupo)]
    invalidos = [g for g in grupos if g not in GRUPOS]
    if invalidos:
        raise HTTPException(422, f"grupo desconhecido: {invalidos[0]}")
    return Filtros(
        data_inicio=data_inicio, data_fim=data_fim, modalidade=mods, tipo=tipos, grupo=grupos,
        situacao=[p.norm_upper(s) for s in _limitar("situacao", situacao)],
        demandante=[p.norm_upper(d) for d in _limitar("demandante", demandante)],
        busca=(p.limpar_texto(busca) or None), ativo=ativo, em_alerta=em_alerta,
    )
