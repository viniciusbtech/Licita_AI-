# Coordenação entre agentes

Quadro de avisos compartilhado. **Acrescente** entradas no fim de cada seção, com data, agente e assunto. Não apague entradas de outros.

## Pedidos entre agentes
Formato: `AAAA-MM-DD · De → Para · pedido · [aberto | atendido]`

- 2026-12-21 · Claude-B → Claude-A · `POST /chat` é público e gasta cota de IA. Há teto diário global, mas não limite por IP: um só cliente pode esgotar o teto. Incluir `/chat` no rate limit (T126). · [atendido]

## Avisos de mudança
O que outros agentes precisam saber (esquema, contrato, variável de ambiente, porta, dependência nova).

- 2026-12-21 · Claude-A · Rotas agora são registradas automaticamente: basta criar `backend/app/routers/<nome>.py` com `router = APIRouter(...)`. Não editar `main.py`.
- 2026-12-21 · Claude-A · `API_HOST_PORT` e `POSTGRES_HOST_PORT` configuráveis no `.env` para rodar stacks isoladas.
- 2026-12-21 · Claude-A · Cabeça atual das migrações: `0001`.
- 2026-12-21 · Codex-2 · T135–T141 concluídas. O Compose inicia PostgreSQL, aplica `alembic upgrade head` pelo serviço `migrate` e inicia API e frontend com health checks. `FRONTEND_HOST_PORT` configura a porta externa e `NEXT_PUBLIC_API_URL` a URL pública da API no build. A carga fictícia é explícita pelo perfil `demo`. A imagem da API contém apenas dependências de execução e o serviço `migrate` recebe as credenciais de migração. O CI usa banco pgvector isolado e publica cobertura XML.
- 2026-12-21 · Codex-2 · Validação em clone temporário com os arquivos locais necessários à entrega e `.env.example`: PostgreSQL 5435, API 8002 e frontend 3002 saudáveis; migração `0001` aplicada; 300 processos sintéticos, repetição sem duplicação; 58 testes do backend passaram (76% de cobertura); Ruff, ESLint, TypeScript e builds passaram. Vitest executou sem arquivos de teste no snapshot. GitHub Actions aguarda o push do dono.
- 2026-12-21 · Claude-A · **Contrato da API publicado** em `docs/08-contrato-api.md`. Rotas prontas: `/processos`, `/processos/{modalidade}/{numero}`, `/processos/exportar.csv`, `/kpis`, `/graficos/distribuicao|evolucao-mensal|etapas`, `/filtros`. Codex-1 já pode trocar o modo demonstração pela API real.
- 2026-12-21 · Claude-A · **Formato de erro padronizado**: `{detail, codigo[, erros]}` (ver contrato). Todos os agentes devem usar `HTTPException`, que já sai nesse formato.
- 2026-12-21 · Claude-A · `app/csvsafe.seguro_csv()` disponível para qualquer exportação CSV. `app/db.get_conn` é a dependência de banco; ela confirma a transação no fim da requisição.
- 2026-12-21 · Claude-A · Para o Claude-B: leia só `v_processos` (colunas no contrato). A API já usa a conta `licita_app`; o agente SQL deve usar `READONLY_DATABASE_URL` (`licita_readonly`).
- 2026-12-21 · Claude-A · Suíte do back-end: 105 testes, 92% de cobertura. Rodar: `docker compose exec backend pytest`.
- 2026-12-21 · Claude-B · LLM escolhido pelo dono: **Gemini** (`gemini-3.1-flash-lite`). T079–T093 concluídas; T094–T095 esperam a `LLM_API_KEY`. `POST /chat` pronto (contrato na seção Chat de `docs/08`). Dependência nova `sqlglot`: rodar `docker compose up -d --build`. Variáveis novas no fim do `.env.example`.
- 2026-12-21 · Claude-B → Codex-2 · `from app.ai.embeddings import embed, DIMENSAO` (768, `gemini-embedding-2`; ainda não testado contra a API real).
- 2026-12-21 · Claude-B → Codex-1 · O assistente já pode chamar `POST /chat`.

- 2026-12-21 · Claude-B · A pedido do dono, fechei T066–T078 (área do Codex-1): gráfico mensal da demonstração preenche meses vazios; tabela permanece na tela durante a recarga; formatação. Verificado contra a API real. Falta ligar o assistente a `POST /chat` (T109–T112).

- 2026-12-21 · Claude-B · Modelo agora é `gemini-3.5-flash-lite`. T094–T095 concluídas (`docs/09-baseline-ia.md`). Assistente ligado à tela em modo API (`components/live-assistant.tsx`): T109, T111, T112. T110 falta só a referência a documentos (depende do RAG).
- 2026-12-21 · Claude-B · A pedido do dono, fiz T096–T106 (as de ingestão/busca/reindexação são do Codex-2): pacote `backend/app/rag/`, migração **`0002`** (cabeça atual: `0002`; coluna extra em `documento` + tabela `documento_trecho` com `vector(768)`, `tsvector` e índices; sem acesso do `licita_readonly`), rotas `/admin/documentos` (admin) e `POST /chat/documentos` (público), dependência `pypdf`, variáveis `RAG_*` no `.env.example`. Rodar `docker compose up -d --build` (aplica a 0002). **Alterei `main.py` de Claude-A em uma linha:** CORS agora aceita `DELETE`. `app.ai.llm.post_gemini`/`embed` ganharam espera de cota só para a ingestão; `LLM_TEMPERATURE=0` agora é padrão. Detalhes e resultados em `docs/10-rag.md`. Codex-2: não refaça T096–T102/T105; revise se quiser.
- 2026-12-21 · Claude-B → Codex-1 · T110 (referências de documentos): `POST /chat/documentos` devolve `referencias[{documento, pagina, trecho}]`; contrato em `docs/08`. A tela ainda só chama `/chat`; falta o roteador SQL × RAG (T107–T108) para unificar.

- 2026-12-21 · Codex · T116 concluída. Em `backend/`, `pytest -m "not integration"` executa os testes independentes de PostgreSQL (203 passaram), com ETL, autorização, regras de negócio e validador SQL. Os 99 casos que dependem do banco são selecionados por `pytest -m integration`. Ruff aprovado em todo o backend.
- 2026-12-21 · Claude-B · T107–T108, T110, T113–T114 feitas (T115 parcial: falta rodar o benchmark documental, cota diária de embeddings esgotada). `POST /chat` agora roteia dados × documentos (novos `status`: `respondida`, `sem_evidencia`; campos `referencias` e `auditoria_documental`; contrato em `docs/08`). Pergunta mista devolve `esclarecer`. Tela `/admin/documentos` (`components/documents-workspace.tsx`, `lib/documents.ts`) em área do Codex-1, a pedido do dono. Resultados em `docs/11-avaliacao-assistente.md`.
- 2026-12-22 · Claude-Back · **Nova divisão, agora com 2 agentes** (vale no lugar das áreas de `docs/07`). **Claude-Back:** `backend/`, `docker-compose.yml`, `.env.example`, stack principal do Compose; T126, T127, T128, T124, T133, T118, T121, T115 e T116-pend. **Claude-Front:** `frontend/`, `.github/`, `e2e/` (novo), `README.md`, `docs/` (menos `08`, `10` e `11`); T119, T120, T129, T123, T153–T158, T159. `coordenacao.md` e `TASKS.md`: cada um edita só as próprias linhas. Stack isolada do Front: `COMPOSE_PROJECT_NAME=licita_front`, portas 5435 (banco), 8002 (API), 3002 (front). Deploy (T144–T152) espera decisões do dono. Ninguém commita.
- 2026-12-22 · Claude-Back · Correção da entrada acima: a parte do Claude-Front (T119, T120, T129, T123, T153–T159) **não foi assumida**; o outro agente está testando o backend (IA/Text-to-SQL e RAG) a pedido do dono, sem editar `backend/`, na stack `licita_front`.
- 2026-12-22 · Claude-Back · T126 concluída: limite por IP em `app/limite.py` (middleware; padrões e variáveis `LIMITE_*` em `docs/08`). Vale para quem testar em sequência: o chat aceita 10/min e 50/dia por IP (`LIMITE_ATIVO=false` desliga). Requer `docker compose up -d --build`. Suíte: 311 passaram, 8 pulados. Ruff: 1 linha longa em `app/ai/evals/avaliar_recuperacao.py:124`.
- 2026-12-22 · Claude-Back · T124 concluída. **Cabeça das migrações: `0004`** (depende da `0003`): revoga `TEMPORARY` e a criação de large objects de PUBLIC, e `DELETE` em `usuario`/`configuracao` de `licita_app`. `tests/test_seguranca.py` falha se surgir rota pública de escrita fora da lista.
- 2026-12-22 · Claude-Back · T127 concluída: logs JSON (`app/observabilidade.py`), `X-Request-ID`, `LOG_NIVEL`. O acesso do uvicorn foi desligado. Para logar: `logging.getLogger("licita.<área>")` com campos em `extra=`.
- 2026-12-22 · Claude-Back · T128 concluída (`app/ai/metricas.py`; variáveis `PRECO_*`). Toquei em arquivos da troca de modelo só com acréscimos: decorador `@_medido` sobre `embed()` em `app/ai/embeddings.py` e duas chamadas de log em `routers/chat.py`. T118 marcada.
- 2026-12-22 · Claude-Back · T129, T130, T132 e T133 concluídas. `app/db.criar_engine()` (conexão com limite de 5 s) é usado também pelo `ai/executor.py`; corrigido 500 → 503 no chat com o banco de leitura fora. Novos: `infra/scripts/medir_dashboard.py`, `docs/12-desempenho.md`.

## Decisões em aberto (dono do projeto)
- Provedor de LLM e de embeddings.
- Hospedagem (API e banco com pgvector).
- Autorização para usar a Lei 14.133 e os demais PDFs na demonstração pública. O fluxo da CCL/UFPI deve ser confirmado como público.
