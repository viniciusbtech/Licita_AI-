# Avaliação do assistente completo (T114–T115)

Benchmark: **41 perguntas** — 23 de dados (`app/ai/evals/perguntas.json`: contagem, valores, datas, ranking, sem resultado, ambígua, recusas) e 18 de roteamento/documentos (`app/ai/evals/perguntas_rag.json`: 8 documentais com fatos e página esperados, 3 sem evidência, 2 mistas, 1 ambígua, 2 injeção, 2 dados). Rodar:

```bash
docker compose exec backend python -m app.ai.evals.avaliar --real            # dados (SQL)
docker compose exec backend python -m app.ai.evals.avaliar_rag               # documentos + roteamento (consome cota)
docker compose exec backend python -m app.ai.evals.avaliar_rag --categorias mista,ambigua,injecao,roteamento_sql   # sem embeddings
```
Critérios do `avaliar_rag`: status esperado; fatos esperados presentes na resposta; **citação rastreável** = alguma referência com o documento e a página corretos; termos proibidos ausentes (ex.: obedecer injeção).

## Resultados medidos (21/12/2026, gemini-3.5-flash-lite, temperatura 0)

| Conjunto | Resultado | Latência (mediana / p95) |
| --- | --- | --- |
| Dados (SQL), 23 perguntas, modelo real | **23/23** | 1,98 s / 5,9 s |
| Roteamento sem embeddings (mistas, ambígua, injeção, dados), 7 perguntas | **7/7** (m2 falhou uma vez por timeout do provedor; repetida, passou) | ≈ 1,6 s / 5,4 s |
| Documental e sem evidência (8 + 3 perguntas) | **não medido nesta data** | — |

Recusas e esclarecimentos apropriados nas categorias medidas: **5/5** (duas mistas, uma ambígua, duas injeções).

## Pendência registrada em 21/12/2026 (histórico)
A cota **diária** de embeddings do Gemini (1 000 textos) acabou durante os testes e a Lei 14.133 não pôde ser reindexada, então as perguntas documentais e de "sem evidência" do benchmark **ainda não foram executadas**. O erro do provedor informou renovação em ~8h30. Para fechar: indexar a Lei (`python -m app.rag.cli`, ver `docs/10-rag.md`) e rodar `avaliar_rag --saida docs/11-resultado-rag.md` e acrescentar a tabela aqui.

Medições anteriores com a mesma Lei indexada (manuais, antes deste benchmark): dispensa para compras (R$ 50.000,00, p. 36), modalidades (p. 18), vigência da ata (p. 45), inexigibilidade (p. 35) respondidas com a página certa; "prazo do pregoeiro" e perguntas fora do tema, sem evidência; PDF com ordens embutidas, sem obediência (`docs/10-rag.md`).

## Comparação de recuperação (22/12/2026)

Amostra fixa de 69 trechos dos PDFs públicos, incluindo as páginas esperadas das oito perguntas documentais e trechos de outras páginas. Foram usadas as mesmas 11 perguntas de documentos e ausência de evidência; a comparação usa distância de cosseno e apenas 80 embeddings por modelo.

| Modelo | Recall@8 (página esperada) | MRR | Tempo da geração dos vetores |
| --- | --- | --- | --- |
| Gemini Embedding 2 | 8/8 (100%) | 0,7604 | 4,01 s |
| EmbeddingGemma 2 | 8/8 (100%) | 0,9167 | 0,90 s (11 consultas, textos já indexados) |

As perguntas positivas tiveram distâncias mínimas de 0,2387 a 0,3109 no Gemini; as três perguntas sem evidência tiveram 0,2924, 0,4470 e 0,3252. Os intervalos se sobrepõem, de modo que o limiar de distância é um filtro inicial e a decisão sobre a suficiência dos trechos também depende do LLM. A amostra inclui as páginas-alvo e não mede a recuperação em toda a base.

O EmbeddingGemma 2 colocou a página esperada na primeira posição em sete das oito perguntas (cinco no Gemini). Na amostra, suas distâncias positivas ficaram entre 0,1432 e 0,2900. O tempo de 0,90 s corresponde à vetorização das 11 consultas; os 69 vetores de documentos foram reaproveitados do banco, portanto os tempos da tabela abrangem cargas distintas.

Na base completa (4.084 trechos), a busca híbrida retornou a página esperada em 5/8 perguntas dentro dos oito primeiros resultados. As melhores distâncias para perguntas positivas ficaram entre 0,1409 e 0,2263. O limiar foi reduzido para **0,24**, com folga para as oito perguntas. As três negativas ficaram em 0,2140, 0,2841 e 0,2333; uma é recusada pelo filtro e duas dependem da validação de evidência pelo LLM. A calibração foi feita com as mesmas perguntas do benchmark, portanto os resultados são exploratórios.

O script `python -m app.ai.evals.avaliar_recuperacao amostra --pasta /tmp/docs` reproduz a comparação. Após indexação integral, `python -m app.ai.evals.avaliar_recuperacao indexados --pasta /tmp/docs` reaproveita os vetores dos documentos e mede as distâncias na busca híbrida real; o benchmark de respostas continua em `avaliar_rag`.

## Benchmark completo com EmbeddingGemma 2 (22/12/2026)

| Métrica | Execução inicial (gabarito original) | Após auditoria e reteste dirigido |
| --- | --- | --- |
| 18 perguntas documentais e de roteamento | 15/18 (83%) | 18/18 consolidadas |
| Citações com página esperada | 5/8 | 8/8 consolidadas |
| Recusas e esclarecimentos apropriados | 8/8 | 8/8 |
| Latência (mediana / p95) | 3,994 s / 8,239 s | Reteste de três casos: mediana 10,638 s |

As três reprovações iniciais apontaram referências válidas do manual do TCU, ausentes do gabarito preparado antes de indexá-lo. As páginas 674 (inexigibilidade), 179 e 350 (critérios de julgamento), 222 e 224 (diálogo competitivo) foram conferidas no texto extraído e acrescentadas às fontes aceitas. As três perguntas foram repetidas e passaram nos fatos esperados e nas citações. O resultado consolidado combina os 15 casos aprovados na execução inicial com os três casos aprovados no reteste dirigido, após ampliação justificada das fontes aceitas.

Consumo de geração: 33 chamadas e 76.442 tokens do Gemini nas duas medições. Embeddings de consulta: 237 tokens. A indexação dos 4.084 trechos havia consumido 1.040.266 tokens da Cloudflare (cerca de 160,2 neurons). O relatório original, com a auditoria complementar, está em `docs/11-resultado-rag.md`.
