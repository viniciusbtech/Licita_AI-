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

## Pendência (T115 não está concluída)
A cota **diária** de embeddings do Gemini (1 000 textos) acabou durante os testes e a Lei 14.133 não pôde ser reindexada, então as perguntas documentais e de "sem evidência" do benchmark **ainda não foram executadas**. O erro do provedor informou renovação em ~8h30. Para fechar: indexar a Lei (`python -m app.rag.cli`, ver `docs/10-rag.md`) e rodar `avaliar_rag --saida docs/11-resultado-rag.md` e acrescentar a tabela aqui.

Medições anteriores com a mesma Lei indexada (manuais, antes deste benchmark): dispensa para compras (R$ 50.000,00, p. 36), modalidades (p. 18), vigência da ata (p. 45), inexigibilidade (p. 35) respondidas com a página certa; "prazo do pregoeiro" e perguntas fora do tema, sem evidência; PDF com ordens embutidas, sem obediência (`docs/10-rag.md`).
