# Desempenho do dashboard (T130, T132)

Meta (RNF02): dashboard em menos de 2 s.

## Como medir
```bash
LIMITE_ATIVO=false   # na API medida
python infra/scripts/medir_dashboard.py --base http://localhost:8000 --repeticoes 20
```

## Resultados (22/12/2026)
API e PostgreSQL 16 locais (Windows 11, banco em container), um usuário, uma requisição por vez. Mede só a API, sem rede nem renderização no navegador. Valores em ms (mediana / p95).

| Rota | 300 processos | 50.100 processos |
| --- | --- | --- |
| `/filtros` | 37 / 63 | 112 / 194 |
| `/kpis` | 17 / 42 | 76 / 90 |
| `/graficos/distribuicao` (modalidade) | 13 / 31 | 28 / 49 |
| `/graficos/evolucao-mensal` | 9 / 32 | 37 / 68 |
| `/graficos/etapas` | 11 / 32 | 49 / 66 |
| `/processos` (1ª página) | 15 / 39 | 92 / 113 |
| `/processos?busca=` | 19 / 34 | 166 / 201 |
| `/processos/exportar.csv` (tudo) | 42 / 79 | 3210 / 3473 |

A carga de 50 mil é a sintética replicada com números diferentes.

## Conclusão
- A meta é cumprida com folga: mesmo somadas uma após a outra, as rotas da tela ficam abaixo de 1 s com 50 mil processos.
- **Nenhum índice ou consulta foi alterado**: não há gargalo que justifique, na escala esperada.
- A exportação completa de 50 mil linhas leva ~3 s. É um download, fora da meta da tela; se incomodar, o caminho é transmitir o CSV em partes.
- Não medido: acesso concorrente, latência de rede em produção e o chat (T131).
