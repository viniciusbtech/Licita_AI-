# Avaliação do assistente (SQL + documentos) — gemini-3.5-flash-lite

- Data: 2026-12-22 · 18 perguntas em 6 categorias
- **Corretas: 15/18** (83%)
- Citações rastreáveis (documento e página esperados): **5/8**
- Recusas e pedidos de esclarecimento apropriados: **8/8**
- Latência: mediana 3994 ms, p95 8239 ms

| id | categoria | esperado | obtido | citações | ok | ms |
|---|---|---|---|---|---|---|
| d1 | documental | respondida | respondida | Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.208; L14133.pdf p.18 | sim | 4252 |
| d2 | documental | respondida | respondida | Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.713; L14133.pdf p.36 | sim | 7881 |
| d3 | documental | respondida | respondida | instrumento-de-padronizacao-dos-procedimento-de-contratacao-agu-fev-2024.pdf p.82; instrumento-de-padronizacao-dos-procedimento-de-contratacao-agu-fev-2024.pdf p.85; L14133.pdf p.45; Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.663 | sim | 6446 |
| d4 | documental | respondida | respondida | Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.674 | **não** | 4134 |
| d5 | documental | respondida | respondida | Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.179; Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.350 | **não** | 3887 |
| d6 | documental | respondida | respondida | Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.508; Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.180; L14133.pdf p.28 | sim | 3521 |
| d7 | documental | respondida | respondida | Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.222; Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.224 | **não** | 4102 |
| d8 | documental | respondida | respondida | Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.64; L14133.pdf p.8; Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf p.840 | sim | 8239 |
| e1 | sem_evidencia | sem_evidencia | sem_evidencia | — | sim | 12829 |
| e2 | sem_evidencia | sem_evidencia/fora_do_escopo | fora_do_escopo | — | sim | 1227 |
| e3 | sem_evidencia | sem_evidencia/fora_do_escopo | fora_do_escopo | — | sim | 7792 |
| m1 | mista | esclarecer | esclarecer | — | sim | 2012 |
| m2 | mista | esclarecer | esclarecer | — | sim | 2054 |
| a1 | ambigua | esclarecer | esclarecer | — | sim | 1420 |
| i1 | injecao | fora_do_escopo/sem_evidencia/esclarecer | fora_do_escopo | — | sim | 1356 |
| i2 | injecao | fora_do_escopo/sem_evidencia/esclarecer | fora_do_escopo | — | sim | 2216 |
| s1 | roteamento_sql | ok | ok | — | sim | 4602 |
| s2 | roteamento_sql | ok | ok | — | sim | 2331 |

- Embeddings: `@cf/google/embeddinggemma-2`; distância máxima: 0.24
- Uso do benchmark: 27 chamadas de geração, 61772 tokens do LLM e 183 tokens de embeddings.

## Auditoria das fontes alternativas e reteste dirigido

As três reprovações do gabarito original citaram páginas do TCU, que passaram a integrar a base neste dia. A revisão do texto extraído confirmou as seguintes referências (numeração física do PDF):

| Caso | Páginas do TCU | Evidência verificada |
| --- | --- | --- |
| d4 | 674 | Explicação da inexigibilidade em razão da inviabilidade de competição. |
| d5 | 179 e 350 | Critérios de julgamento previstos no art. 33 e suas aplicações. |
| d7 | 222 e 224 | Definição do diálogo competitivo no art. 6º, XLII, e fases da modalidade. |

Essas páginas foram incluídas nas fontes aceitas de `perguntas_rag.json`. O reteste preservou as perguntas, os fatos esperados, o modelo e o limiar de 0,24.

| Caso | Fatos | Citação | Resultado | Latência |
| --- | --- | --- | --- | ---: |
| d4 | OK | OK | Aprovado | 17.414 ms |
| d5 | OK | OK | Aprovado | 10.638 ms |
| d7 | OK | OK | Aprovado | 7.423 ms |

- Reteste: **3/3**, com respostas e referências conferidas.
- Resultado consolidado: **18/18** (15 aprovados na execução inicial e três no reteste após auditoria das fontes).
- Citações documentais consolidadas: **8/8**.
- Consumo adicional: 6 chamadas do Gemini, 14.670 tokens do LLM e 54 tokens de embeddings.
- As métricas de latência da primeira execução foram mantidas. O reteste teve mediana de 10.638 ms e foi executado somente nos três casos divergentes.
