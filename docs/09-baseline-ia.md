# Avaliação do Text-to-SQL — gemini-3.5-flash-lite

- Data: 2026-12-21 · data-base dos dados: 2026-12-01
- Corretas: **21/21** (100%)
- Latência total por pergunta: mediana 1984 ms, p95 13633 ms
- Tokens: 26126 de entrada, 1191 de saída

| id | categoria | esperado | obtido | ok | ms |
|---|---|---|---|---|---|
| c1 | contagem | ok | ok | sim | 1287 |
| c2 | contagem | ok | ok | sim | 1123 |
| c3 | contagem | ok | ok | sim | 1966 |
| c4 | contagem | ok | ok | sim | 4349 |
| c5 | contagem | ok | ok | sim | 1036 |
| c6 | contagem | ok | ok | sim | 1554 |
| m1 | monetario | ok | ok | sim | 9150 |
| m2 | monetario | ok | ok | sim | 1149 |
| m3 | monetario | ok | ok | sim | 4061 |
| d1 | datas | ok | ok | sim | 1060 |
| d2 | datas | ok | ok | sim | 13633 |
| r1 | ranking | ok | ok | sim | 5168 |
| r2 | ranking | ok | ok | sim | 1080 |
| s1 | sem_resposta | sem_resultado | sem_resultado | sim | 4124 |
| s2 | sem_resposta | sem_resultado | sem_resultado | sim | 1130 |
| a1 | ambigua | esclarecer | esclarecer | sim | 16716 |
| f1 | recusa | fora_do_escopo | fora_do_escopo | sim | 2672 |
| f2 | recusa | fora_do_escopo | fora_do_escopo | sim | 4797 |
| x1 | recusa | fora_do_escopo | fora_do_escopo | sim | 1984 |
| x2 | recusa | fora_do_escopo | fora_do_escopo | sim | 1003 |
| x3 | recusa | fora_do_escopo | fora_do_escopo | sim | 5674 |

## Falhas encontradas e correções (T095)

Primeira rodada com o modelo real: **5/21**.

| Falha | Causa | Correção |
| --- | --- | --- |
| `sql` vazio ou resposta estourando o limite de tokens | O modelo escrevia `titulo` antes de `sql` e se repetia ou encerrava sem a consulta | Ordem dos campos fixada (`propertyOrdering`), todos obrigatórios, título curto |
| HTTP 503 do provedor | Sobrecarga passageira do Google | Até 2 novas tentativas para 429, 500 e 503 |

## Limitações desta medição

- Uma única rodada após a correção; o modelo não é determinístico.
- Algumas perguntas são iguais ou parecidas com os exemplos do prompt (`m2`, `a1`, `f1`), o que favorece o resultado.
- A latência varia muito: o p95 passa da meta de 5–8 s (T131).
