# Licita_AI — Divisão de trabalho entre 4 agentes

Os agentes compartilham **a mesma pasta** do projeto. Conflitos acontecem por **arquivo**, não por branch. Por isso cada agente tem diretórios próprios e regras de convivência.

| Agente | Papel | Área |
| --- | --- | --- |
| **Claude-A** | Dados, API e segurança do back-end | `backend/app/routers` (processos, KPIs, export), `backend/app/services`, auth |
| **Claude-B** | Inteligência artificial | `backend/app/ai/` (Text-to-SQL, RAG, roteador, chat) |
| **Codex-1** | Front-end | `frontend/` |
| **Codex-2** | Infra, qualidade, ingestão de documentos e publicação | `infra/`, `.github/`, `backend/app/rag/`, Dockerfiles, CI, E2E, documentação final |

O **dono do repositório** (usuário) faz todos os commits e pushes. Nenhum agente commita.

---

## 1. Regras de convivência

1. **Cada agente só edita a sua área.** Para mexer na área de outro, deixa um pedido em `docs/coordenacao.md` (seção "Pedidos entre agentes") e continua.
2. **Rotas:** crie um arquivo novo em `backend/app/routers/` com um objeto `router`. Ele é registrado automaticamente. **Ninguém edita `main.py`.**
3. **Migrações (Alembic):** a cadeia é linear. Antes de criar uma, rode `alembic heads` e confirme que há **uma** cabeça. Use o próximo número livre, com `down_revision` apontando para ela. Dono do esquema: Claude-A. Tabelas do RAG: Codex-2. Tabelas de IA (se houver): Claude-B. Avise em `docs/coordenacao.md` ao criar.
4. **Arquivos compartilhados** (`pyproject.toml`, `docker-compose.yml`, `.env.example`, `README.md`): só **acrescente** linhas, nunca reescreva o arquivo inteiro. Releia o arquivo antes de editar.
5. **`TASKS.md`:** marque **só as suas tasks**, com edição de uma linha. Nunca regrave o arquivo. (Ele é local e não vai para o Git.)
6. **Banco e containers:** o teste de cada agente deve rodar com **rollback** (padrão em `tests/conftest.py`). Para isolamento total, cada agente pode subir a sua própria stack: `COMPOSE_PROJECT_NAME=licita_<agente> POSTGRES_HOST_PORT=<porta> API_HOST_PORT=<porta> docker compose up -d` (sugestão: Claude-A 5433/8000, Claude-B 5434/8001, Codex-2 5435/8002).
7. **Contrato primeiro:** o contrato da API (esquemas JSON) é publicado antes da implementação. O front consome o contrato, não o código.
8. **Definição de pronto de uma task:** código + testes passando + lint limpo + task marcada + nota em `docs/coordenacao.md` se afeta outro agente.
9. **Segurança:** nunca commitar `.env`, chaves, PDFs ou dados reais.

---

## 2. Atribuição das tasks

Legenda: ✅ feita · ⏳ em andamento · ⬜ a fazer

### Claude-A — dados, API e segurança
| Tasks | Entrega |
| --- | --- |
| T042 | Camadas: rotas, serviços, persistência e esquemas |
| T043–T045 | Listagem paginada, detalhe e filtros de processos (lê `v_processos`) |
| T046–T049 | KPIs, alertas, distribuições e evolução mensal |
| T050 | Exportação CSV com os mesmos filtros e proteção contra fórmulas |
| T051–T052 | Padrão de erros/HTTP e testes de KPIs com dados conhecidos |
| T056–T060 | Perfil ADMIN, proteção de rotas, sessão/CORS e testes de autorização |
| T126 | Rate limiting e limites de uso (**crítica**: o chat é público) |
| T127 | Logs JSON com identificador de requisição |
| T116–T117 | Testes unitários e de integração da API |
| T122 | Cobertura mínima de 70% |
| T124, T133 | Revisão de permissões do banco; testes de indisponibilidade |
| **Primeira entrega** | **`docs/08-contrato-api.md`**: esquemas de `/processos`, `/kpis`, `/graficos`, `/export` — para o Codex-1 não esperar |

### Claude-B — inteligência artificial
| Tasks | Entrega |
| --- | --- |
| T079–T080 | Adaptador de LLM e de **embeddings** (timeout e limite de consumo). Define a dimensão vetorial |
| T081–T082 | Contexto do esquema (`v_processos`) e geração de SQL estruturada |
| T083 | Validador SQL com parser (só `SELECT`, objetos permitidos) |
| T084–T085 | Execução com `licita_readonly`, timeout, limite de linhas |
| T086–T088 | Resposta fundamentada, ambiguidade, sem resultado/fora de escopo |
| T089–T090 | Endpoint de chat público e metadados de auditoria (SQL, fonte, limites) |
| T091–T095 | Avaliações (evals), testes de ataque e de prompt injection, baseline |
| T103–T104 | Resposta do RAG com citação de documento/página e "sem evidência" |
| T106–T108 | Documentos como dados não confiáveis; roteador SQL × RAG; perguntas mistas |
| T114–T115 | Benchmark de ≥ 15 perguntas e avaliação |
| T118, T121 | Testes de integração do RAG; separar evals determinísticos dos que chamam LLM |
| T128, T131 | Métricas de IA (tokens, latência, custo) e medição do chat |
| **Primeira entrega** | O contrato do chat (`POST /chat`, formato da resposta, da tabela e da fonte) em `docs/08-contrato-api.md`, seção IA |

### Codex-1 — front-end
| Tasks | Entrega |
| --- | --- |
| T061–T065 | Componentes, login do Administrador, layout, cliente de API, estados (grande parte já feita) |
| T066–T068 | Cartões, gráficos e evolução mensal |
| T069–T073 | Tabela, filtros cruzados, busca, "última atualização" e download CSV |
| T074 | Exportação PDF do relatório filtrado |
| T075–T076 | Tela de importação (upload e **sincronizar Google Sheets**) e histórico de cargas/erros |
| T077–T078 | Responsividade, teclado, contraste e validação do fluxo completo |
| T109–T112 | Interface do chat: tabela, referências, "Ver consulta/fonte", progresso/streaming |
| T113 | Tela administrativa de documentos |
| T119 | Testes de componentes (Vitest) |
| T159 | Screenshots |
| **Pendência** | Corrigir o erro de lint em `shell.tsx` e rodar `npm run format` quando estiver sozinho no front |

### Codex-2 — infra, qualidade, ingestão e publicação
| Tasks | Entrega |
| --- | --- |
| T009 | Quadro do GitHub Projects e issues (`infra/scripts/criar-issues.sh`; exige `gh` e repositório) |
| T135–T139 | Dockerfiles (back e front), Compose completo, health checks, migração e carga de demonstração, teste de clone limpo |
| T140–T141 | GitHub Actions: lint, tipos, testes, cobertura, build, PostgreSQL com pgvector |
| T129 | Auditoria de dependências |
| T096–T101 | **Ingestão do RAG**: seleção de PDFs, upload admin, extração com página, chunks, embeddings, tabelas pgvector |
| T102, T105 | Busca vetorial e reindexação/remoção sem vetores órfãos |
| T120 | Testes E2E (Playwright): filtros, importação, chat |
| T123 | Documentar como rodar toda a suíte |
| T130, T132 | Medição de latência do dashboard e otimização de índices |
| T125, T134 | Revisão final de exposição de dados; riscos residuais e recuperação |
| T144–T152 | Deploy: comparar provedores, banco, API, front, smoke tests (**precisa das suas contas**) |
| T153–T158, T161–T163 | README final, diagramas, endpoints, resultados, release v1.0.0 |

### Com o dono do projeto (você)
T142 (proteção de branch), T143 (segredos do CD), T160 (vídeo), T164–T165 (currículo, LinkedIn e entrevista), e as decisões de provedor de IA e hospedagem.

> **T149** (conta demo GESTOR) está obsoleta: a leitura é pública.
> **T027** foi retirada. **T028 e T040** já foram concluídas.

---

## 3. Interfaces entre os agentes

| De → Para | Interface | Onde fica |
| --- | --- | --- |
| Claude-A → Codex-1 | Contrato REST (JSON) de processos, KPIs, export | `docs/08-contrato-api.md` + `/openapi.json` |
| Claude-B → Codex-1 | `POST /chat` (resposta, tabela, fonte, erros) | `docs/08-contrato-api.md` |
| Claude-B → Codex-2 | `embed(textos) -> vetores` e a **dimensão vetorial** | `backend/app/ai/embeddings.py` |
| Codex-2 → Claude-B | `buscar(embedding, k) -> [Trecho(documento, pagina, texto, score)]` | `backend/app/rag/store.py` |
| Codex-2 → Codex-1 | Rotas de documentos (upload, status, remoção) | `docs/08-contrato-api.md` |
| Claude-A → todos | Esquema do banco e a view `v_processos` (**só ela** é lida pela IA) | `backend/alembic/` |
| Todos → Claude-A | Pedido de coluna nova na view: abrir pedido em `docs/coordenacao.md` | |

## 4. Ordem e dependências

```
Agora, em paralelo
  Claude-A  contrato da API → T042–T052
  Claude-B  T079–T085 (adaptador, contexto, validador SQL)
  Codex-1   T066–T073 contra o contrato (dados simulados até a API existir)
  Codex-2   T135–T141 (Docker, CI) → T096–T101 (ingestão do RAG)

Depois
  Claude-A  T056–T060, T126, T127
  Claude-B  T086–T095 → T103–T108
  Codex-1   T075–T076, T109–T113
  Codex-2   T102, T105 → T120 → T130–T134

Por último, juntos
  Avaliações, revisão de segurança, deploy, documentação e release
```

**Bloqueios conhecidos:** a escolha do **provedor de IA e a chave** (Claude-B, T079) e as **contas de hospedagem** (Codex-2, T144+) dependem de você.

---

## 5. Prompts de partida

Cole o texto do agente correspondente na primeira mensagem. Todos começam com:

> Você trabalha no projeto **Licita_AI** (pasta atual). Antes de qualquer coisa leia `docs/07-divisao-agentes.md`, `docs/02-regras-de-negocio.md`, `docs/04-arquitetura.md` e `README.md`. Respeite as regras de convivência do item 1 e **não faça commits**. Trabalhe só nas tasks do seu agente; ao terminar uma, marque-a em `TASKS.md` (uma linha) e registre em `docs/coordenacao.md` o que outros agentes precisam saber.

**Claude-B:**
> Você é o **Claude-B (IA)**. Tasks: T079–T095, T103–T108, T114–T115, T118, T121, T128, T131. Comece pelo adaptador de LLM/embeddings, pelo contexto da view `v_processos` e pelo validador SQL. O agente de SQL só usa a conta `licita_readonly` e a view `v_processos`. Segurança em duas camadas (parser + banco). Pergunte ao dono do projeto qual provedor de LLM usar antes de implementar chamadas reais; enquanto isso, trabalhe com um provedor simulado nos testes.

**Codex-1:**
> Você é o **Codex-1 (front-end)**. Tasks: T061–T078, T109–T113, T119, T159. Você só edita `frontend/`. Consuma a API pelo contrato em `docs/08-contrato-api.md`; enquanto ele não existir, use o modo demonstração. Corrija o erro de lint em `shell.tsx` e mantenha `npm run lint`, `npm run typecheck` e `npm test` verdes.

**Codex-2:**
> Você é o **Codex-2 (infra e qualidade)**. Tasks: T009, T096–T102, T105, T120, T123, T125, T129–T141, T144–T163. Você é dono de `infra/`, `.github/`, Dockerfiles, `backend/app/rag/` e da documentação final. Comece pelo Dockerfile do front, pelo Compose completo e pelo CI; depois a ingestão do RAG. Para o RAG, aguarde o `embed()` do Claude-B (ou use um embedder simulado) e crie a migração das tabelas com pgvector seguindo a regra 3.
