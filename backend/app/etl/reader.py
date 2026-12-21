"""Leitura de CSV e XLSX para uma lista de dicionários com cabeçalhos canônicos."""
import csv
import io
from pathlib import Path

from openpyxl import load_workbook

from app.etl.parsing import limpar_texto, sem_acento

CAMPOS_OBRIGATORIOS = [
    "modalidade", "numero_processo", "objeto", "demandante",
    "tipo", "data_abertura", "situacao", "setor_atual",
]
CAMPOS_OPCIONAIS = [
    "valor_estimado", "valor_final", "data_publicacao", "data_entrada_etapa",
    "data_ultima_movimentacao", "data_encerramento", "natureza_dados",
]

ALIASES = {
    "modalidade": ["modalidade", "modalidade_licitacao"],
    "numero_processo": ["numero_processo", "n_processo", "processo", "numero", "no_processo"],
    "objeto": ["objeto", "descricao", "descricao_objeto"],
    "demandante": ["demandante", "unidade_demandante", "unidade_requisitante", "requisitante"],
    "tipo": ["tipo", "tipo_objeto", "bens_servicos"],
    "data_abertura": ["data_abertura", "abertura", "data_de_abertura"],
    "situacao": ["situacao", "status", "etapa"],
    "setor_atual": ["setor_atual", "setor", "local_atual"],
    "valor_estimado": ["valor_estimado", "valor", "valor_previsto"],
    "valor_final": ["valor_final", "valor_homologado", "valor_adjudicado"],
    "data_publicacao": ["data_publicacao", "publicacao"],
    "data_entrada_etapa": ["data_entrada_etapa", "entrada_etapa"],
    "data_ultima_movimentacao": ["data_ultima_movimentacao", "ultima_movimentacao"],
    "data_encerramento": ["data_encerramento", "encerramento", "data_conclusao"],
    "natureza_dados": ["natureza_dados"],
}


class ArquivoInvalido(ValueError):
    pass


def _chave(cabecalho: object) -> str:
    return sem_acento(limpar_texto(cabecalho)).lower().replace(" ", "_").replace("-", "_")


def _mapa_cabecalhos(cabecalhos: list[str]) -> dict[str, str]:
    """Retorna {cabecalho_original: campo_canonico}."""
    por_alias = {a: campo for campo, lista in ALIASES.items() for a in lista}
    mapa = {}
    for original in cabecalhos:
        campo = por_alias.get(_chave(original))
        if campo and campo not in mapa.values():
            mapa[original] = campo
    faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in mapa.values()]
    if faltando:
        raise ArquivoInvalido("colunas obrigatórias ausentes: " + ", ".join(faltando))
    return mapa


def _decodificar(conteudo: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return conteudo.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ArquivoInvalido("codificação não suportada")


def _linhas_csv(conteudo: bytes) -> list[dict]:
    texto = _decodificar(conteudo)
    if not texto.strip():
        raise ArquivoInvalido("arquivo vazio")
    try:
        delim = csv.Sniffer().sniff(texto[:4096], delimiters=";,\t").delimiter
    except csv.Error:
        delim = ";"
    return list(csv.DictReader(io.StringIO(texto), delimiter=delim))


def _linhas_xlsx(conteudo: bytes) -> list[dict]:
    wb = load_workbook(io.BytesIO(conteudo), read_only=True, data_only=True)
    linhas = list(wb.active.iter_rows(values_only=True))
    if not linhas:
        raise ArquivoInvalido("arquivo vazio")
    cab = [limpar_texto(c) for c in linhas[0]]
    return [dict(zip(cab, r, strict=False)) for r in linhas[1:] if any(c is not None for c in r)]


def ler_arquivo(nome: str, conteudo: bytes) -> list[dict]:
    """Devolve linhas com chaves canônicas. Levanta ArquivoInvalido se o cabeçalho não servir."""
    ext = Path(nome).suffix.lower()
    if ext == ".csv":
        bruto = _linhas_csv(conteudo)
    elif ext == ".xlsx":
        bruto = _linhas_xlsx(conteudo)
    else:
        raise ArquivoInvalido(f"extensão não suportada: {ext}")
    if not bruto:
        raise ArquivoInvalido("arquivo sem linhas de dados")
    mapa = _mapa_cabecalhos(list(bruto[0].keys()))
    return [{campo: linha.get(orig) for orig, campo in mapa.items()} for linha in bruto]
