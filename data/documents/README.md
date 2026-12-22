# Documentos do assistente (RAG)

Os PDFs **não são versionados** (estão no `.gitignore`; um deles tem 46 MB). Coloque-os nesta pasta para indexá-los.

| Arquivo esperado | Fonte |
| --- | --- |
| `L14133.pdf` | Lei 14.133/2021 (Planalto) |
| `INEXIGIBILIDADEart74Ipdf.pdf` | Art. 74 — inexigibilidade |
| `instrumento-de-padronizacao-dos-procedimento-de-contratacao-agu-fev-2024.pdf` | AGU |
| `Listas de verificação da AGU.pdf` | AGU |
| `Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf` | TCU |
| `Fluxos e instruções processuais da CCL_UFPI.pdf` | UFPI — público (confirmado pelo dono em 22/12/2026) |

`manifesto.json` define quais entram na demonstração (`publico: true`). Os seis documentos foram autorizados pelo dono para a demonstração em 22/12/2026. As fontes aparecem com documento, página e trecho, sem link para o arquivo. Para indexar: `python -m app.rag.cli <pasta>` (ver README da raiz e `docs/10-rag.md`).

TODO: acrescentar aqui os links oficiais de cada documento.
