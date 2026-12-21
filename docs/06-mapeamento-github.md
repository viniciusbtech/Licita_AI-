# Licita_AI — Mapeamento de requisitos para issues e GitHub Projects (T009)

Cada task `Txxx` de `TASKS.md` vira **uma issue**. Os requisitos (RF/RNF) aparecem como rótulos e como referência no corpo da issue.

## Quadro do GitHub Projects

Colunas (campo **Status**): **Backlog → To Do → In Progress → Review → Done**

| Coluna | Regra |
| --- | --- |
| Backlog | Todas as tasks ainda não priorizadas, inclusive o pós-MVP |
| To Do | Tasks da etapa atual, com dependências resolvidas |
| In Progress | No máximo 2–3 por vez por pessoa/agente |
| Review | Pull Request aberto, aguardando CI e revisão |
| Done | Integrada na `main` com CI verde |

## Milestones (etapas de `TASKS.md`)

| Milestone | Tasks |
| --- | --- |
| M1 — Planejamento e ambiente | T001–T018 |
| M2 — Banco e ingestão | T019–T041 |
| M3 — API e autorização | T042–T060 |
| M4 — Dashboard | T061–T078 |
| M5 — Text-to-SQL | T079–T095 |
| M6 — RAG e chat | T096–T115 |
| M7 — Qualidade e infra | T116–T143 |
| M8 — Deploy e portfólio | T144–T165 |

## Rótulos

- **Área:** `area:frontend`, `area:backend`, `area:db`, `area:ia`, `area:infra`, `area:docs`
- **Tipo:** `tipo:feature`, `tipo:test`, `tipo:seguranca`, `tipo:docs`
- **Prioridade:** `prio:mvp`, `prio:pos-mvp`
- **Requisito:** `RF01` … `RF13`, `RNF01` … `RNF07`

## Rastreabilidade requisito → tasks

| Requisito | Tasks principais |
| --- | --- |
| RF01 Upload/sincronização | T029, T038, T040, T075 |
| RF02 ETL e validação | T029–T037, T041 |
| RF03 Lotes de importação | T021, T036, T039, T076 |
| RF04 KPIs | T046, T047, T066 |
| RF05 Gráficos | T048, T049, T067, T068 |
| RF06 Filtros | T045, T070, T071 |
| RF07 Exportação | T050, T073, T074 |
| RF08 Text-to-SQL | T079–T090 |
| RF09 RAG | T096–T106 |
| RF10 Ver fonte | T090, T111 |
| RF11 Guardrails | T088, T104, T108 |
| RF12 Autenticação (só Admin) | T053–T060, T062, T063 |
| RF13 Rate limit (novo) | T126 |
| RNF01 SQL somente leitura | T024, T025, T083–T085, T093, T124 |
| RNF02 Desempenho | T130–T132 |
| RNF03 Privacidade | T016, T027, T028, T125, T152, T162 |
| RNF04 Observabilidade | T127, T128 |
| RNF05 Cobertura | T116–T118, T122 |
| RNF06 Custo da IA (novo) | T080, T126, T128 |
| RNF07 Acessibilidade (novo) | T061, T077 |

## Ajustes em `TASKS.md` decorrentes da decisão "leitura pública" (ADR-002)

| Task | Ajuste |
| --- | --- |
| T006 | Wireframes sem login para o público; só login do Administrador |
| T053–T060 | Reduzidas ao Administrador; remover perfil GESTOR |
| T058 | Dashboard, exportação e chat deixam de exigir autenticação |
| T062–T063 | Login e proteção de rotas só para `/admin/*` |
| T126 | Passa a ser **crítica para o MVP**: rate limit e teto de custo no chat público |
| T149 | Obsoleta — sem conta demo, pois a demo é aberta |

## Como criar as issues

O script `infra/scripts/criar-issues.sh` lê `TASKS.md` e cria uma issue por task (título `Txxx — …`), com milestone pela faixa da task. Por padrão roda em **modo simulação** (`--dry-run`) e só imprime o que faria. Pré-requisitos: repositório criado no GitHub (T010) e `gh auth login`.

```bash
./infra/scripts/criar-issues.sh --dry-run            # simula
./infra/scripts/criar-issues.sh --repo USUARIO/licita-ai   # cria de fato
```

O GitHub Projects em si (quadro e colunas) é criado pela interface do GitHub, ou com `gh project create` — ver o roteiro no cabeçalho do script. Isso depende do repositório existir, então **T009 só será marcada como concluída depois que o quadro estiver criado**.
