"""Converte e valida uma linha canônica. Retorna (registro, erros)."""
from app.etl import parsing as p
from app.etl.reader import CAMPOS_OBRIGATORIOS

CAMPOS_DATA = ["data_abertura", "data_publicacao", "data_entrada_etapa",
               "data_ultima_movimentacao", "data_encerramento"]


def validar_linha(linha: dict) -> tuple[dict | None, list[tuple[str, str, str]]]:
    """Erros são tuplas (campo, mensagem, valor_bruto). Sem erros -> registro pronto."""
    erros: list[tuple[str, str, str]] = []
    reg: dict = {}

    def tentar(campo: str, fn):
        try:
            return fn(linha.get(campo))
        except p.ValorInvalido as exc:
            erros.append((campo, str(exc), p.limpar_texto(linha.get(campo))))
            return None

    for campo in CAMPOS_OBRIGATORIOS:
        if not p.limpar_texto(linha.get(campo)):
            erros.append((campo, "campo obrigatório vazio", ""))
    if erros:
        return None, erros

    reg["modalidade"] = tentar("modalidade", p.norm_modalidade)
    reg["tipo"] = tentar("tipo", p.norm_tipo)
    reg["numero_processo"] = p.limpar_texto(linha["numero_processo"])
    reg["objeto"] = p.limpar_texto(linha["objeto"])
    reg["demandante"] = p.norm_upper(linha["demandante"])
    reg["situacao"] = p.norm_upper(linha["situacao"])
    reg["setor_atual"] = p.norm_upper(linha["setor_atual"])
    reg["natureza_dados"] = p.limpar_texto(linha.get("natureza_dados")) or "REAL"
    for campo in ("valor_estimado", "valor_final"):
        reg[campo] = tentar(campo, p.parse_moeda)
        if reg[campo] is not None and reg[campo] < 0:
            erros.append((campo, "valor negativo", p.limpar_texto(linha.get(campo))))
    for campo in CAMPOS_DATA:
        reg[campo] = tentar(campo, p.parse_data)

    ab = reg.get("data_abertura")
    for campo in ("data_ultima_movimentacao", "data_encerramento"):
        if ab and reg.get(campo) and reg[campo] < ab:
            erros.append((campo, "anterior à data de abertura", str(reg[campo])))
    return (None, erros) if erros else (reg, [])
