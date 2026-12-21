"""Gera data/sample/amostra_{valida,invalida}.{csv,xlsx}. Dados 100% fictícios.

Uso (no container do backend, que tem openpyxl):
    python gerar_amostras.py SAIDA_DIR
"""
import csv
import sys
from pathlib import Path

from openpyxl import Workbook

CAB = ["modalidade", "numero_processo", "objeto", "demandante", "tipo", "data_abertura",
       "situacao", "setor_atual", "valor_estimado", "data_ultima_movimentacao",
       "data_encerramento", "natureza_dados"]
S = "SINTÉTICO"

VALIDA = [
    ["Pregão", "AMOSTRA-PE-001/2026", "Computadores - fictício", "Unidade A", "BENS",
     "2026-03-02", "PGF", "PGF", "R$ 1.250.000,00", "2026-11-10", "", S],
    ["pregao", "AMOSTRA-PE-002/2026", "Licenciamento - fictício", "UNIDADE B", "servicos",
     "02/04/2026", "EDITAL", "CCL", "980.500,50", "20/11/2026", "", S],
    ["Dispensa", "AMOSTRA-DI-001/2026", "Material de escritório - fictício", "Unidade C",
     "BENS", "2026-05-15", "CONCLUÍDO", "ENCERRADO", "8500.00", "2026-06-20", "2026-06-20", S],
    ["Dispensa", "AMOSTRA-DI-002/2026", "Apoio técnico - fictício", "Unidade A", "SERVIÇOS",
     "2026-08-01", "ARQUIVADO PELO DEMANDANTE", "ENCERRADO", "R$ 4.300,00", "2026-08-10",
     "2026-08-10", S],
    ["Inexigibilidade", "AMOSTRA-IN-001/2026", "Capacitação - fictício", "Unidade D",
     "SERVIÇOS", "2026-02-10", "PESQUISA DE PREÇOS", "CCL", "15000", "2026-10-01", "", S],
    ["Pregão", "AMOSTRA-PE-003/2026", "Mobiliário - fictício", "Unidade E", "BENS",
     "2026-01-20", "DESERTO", "ENCERRADO", "320.000,00", "2026-04-02", "2026-04-02", S],
]

INVALIDA = [
    ["Pregão", "INV-PE-001/2026", "Linha válida - fictício", "Unidade A", "BENS",
     "2026-03-02", "PGF", "PGF", "1000.00", "2026-11-10", "", S],
    ["Pregão", "INV-PE-002/2026", "Data impossível", "Unidade A", "BENS",
     "31/02/2026", "PGF", "PGF", "1000.00", "", "", S],
    ["Concorrência", "INV-PE-003/2026", "Modalidade desconhecida", "Unidade A", "BENS",
     "2026-03-02", "PGF", "PGF", "1000.00", "", "", S],
    ["Dispensa", "INV-DI-004/2026", "", "Unidade B", "BENS",
     "2026-03-02", "PGF", "PGF", "1000.00", "", "", S],
    ["Dispensa", "INV-DI-005/2026", "Valor não numérico", "Unidade B", "BENS",
     "2026-03-02", "PGF", "PGF", "abc", "", "", S],
    ["Dispensa", "INV-DI-006/2026", "Valor negativo", "Unidade B", "BENS",
     "2026-03-02", "PGF", "PGF", "-100,00", "", "", S],
    ["Inexigibilidade", "INV-IN-007/2026", "Encerramento antes da abertura", "Unidade C",
     "SERVIÇOS", "2026-06-10", "CONCLUÍDO", "ENCERRADO", "500", "", "2026-06-01", S],
    ["Inexigibilidade", "INV-IN-008/2026", "Situação nova (vira DESCONHECIDO)", "Unidade C",
     "SERVIÇOS", "2026-06-10", "EM DILIGÊNCIA EXTERNA", "CCL", "500", "2026-07-01", "", S],
    ["Pregão", "INV-PE-009/2026", "Outra linha válida", "Unidade D", "SERVIÇOS",
     "2026-04-05", "EDITAL", "CCL", "2500,00", "2026-09-09", "", S],
    ["Pregão", "INV-PE-001/2026", "Linha válida - fictício", "Unidade A", "BENS",
     "2026-03-02", "PGF", "PGF", "1000.00", "2026-11-10", "", S],  # duplicata idêntica
]


def grava(base: Path, nome: str, linhas: list[list[str]]) -> None:
    with open(base / f"{nome}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        w.writerow(CAB)
        w.writerows(linhas)
    wb = Workbook()
    ws = wb.active
    ws.append(CAB)
    for linha in linhas:
        ws.append(linha)
    wb.save(base / f"{nome}.xlsx")


if __name__ == "__main__":
    saida = Path(sys.argv[1])
    saida.mkdir(parents=True, exist_ok=True)
    grava(saida, "amostra_valida", VALIDA)
    grava(saida, "amostra_invalida", INVALIDA)
