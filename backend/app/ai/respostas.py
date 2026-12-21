"""Texto da resposta montado pelo servidor a partir do resultado (T086, T088).

O modelo não redige números: eles saem direto do banco, sem passar por float.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.ai.executor import Resultado

SEM_RESULTADO = "Não encontrei processos que atendam a essa pergunta."
FORA_DO_ESCOPO = (
    "Só respondo perguntas sobre os dados dos processos de compras (quantidades, valores, "
    "datas, situações, modalidades e unidades demandantes) e sobre os documentos cadastrados "
    "(leis e manuais de contratação)."
)
MISTA = (
    "Sua pergunta mistura dados dos processos e conteúdo de documentos. Faça duas perguntas "
    "separadas: uma sobre os dados e outra sobre os documentos."
)
BLOQUEADA = "Não posso executar essa consulta. Reformule a pergunta sobre os processos."
DEMORADA = "A consulta demorou demais e foi cancelada. Tente uma pergunta mais específica."
ESCLARECER = "Pode detalhar a pergunta? Diga o período, a modalidade ou o critério desejado."
LINHAS_NO_TEXTO = 5


def formatar(coluna: str, valor) -> str:
    if valor is None:
        return "não informado"
    if isinstance(valor, bool):
        return "sim" if valor else "não"
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, (int, float, Decimal)):
        dinheiro = "valor" in coluna.lower()
        if isinstance(valor, int) and not dinheiro:
            # Anos e meses (EXTRACT) não levam separador de milhar.
            return str(valor)
        numero = Decimal(str(valor))
        if not dinheiro and numero == numero.to_integral_value():
            return str(int(numero))
        texto = f"{numero.quantize(Decimal('0.01'), ROUND_HALF_UP):,.2f}"
        texto = texto.replace(",", "_").replace(".", ",").replace("_", ".")
        return f"R$ {texto}" if dinheiro else texto
    return str(valor)


def vazio(resultado: Resultado) -> bool:
    """Sem linhas, ou um agregado sobre nada (ex.: SUM devolvendo NULL)."""
    if not resultado.linhas:
        return True
    return len(resultado.linhas) == 1 and all(v is None for v in resultado.linhas[0])


def redigir(titulo: str, resultado: Resultado) -> str:
    titulo = " ".join(titulo.split())[:120].rstrip(".:") or "Resultado"
    colunas, linhas = resultado.colunas, resultado.linhas

    def descrever(linha: list) -> str:
        if len(colunas) == 1:
            return formatar(colunas[0], linha[0])
        return ", ".join(
            f"{c.replace('_', ' ')}: {formatar(c, v)}" for c, v in zip(colunas, linha, strict=True)
        )

    if len(linhas) == 1:
        return f"{titulo}: {descrever(linhas[0])}."
    quantas = f"mais de {len(linhas)}" if resultado.truncado else str(len(linhas))
    primeiras = "; ".join(descrever(x) for x in linhas[:LINHAS_NO_TEXTO])
    resto = ""
    if len(linhas) > LINHAS_NO_TEXTO or resultado.truncado:
        resto = f" A tabela mostra {len(linhas)} linhas."
    return f"{titulo} ({quantas} linhas). Primeiras: {primeiras}.{resto}"
