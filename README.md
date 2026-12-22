# Licita_AI

Plataforma web **pública** para acompanhar processos de compras públicas (Pregão, Dispensa e Inexigibilidade) com dashboard e um assistente de IA em português (Text-to-SQL + RAG) que mostra a fonte de cada resposta.

> Em desenvolvimento. Os dados de demonstração são **fictícios** (`data/mock/`).

## Como rodar (desenvolvimento)
```bash
cp .env.example .env      # ajuste as senhas
docker compose up -d --build
curl localhost:8000/health
curl localhost:8000/health/db
```
Frontend em http://localhost:3000, API em http://localhost:8000 (docs em `/docs`) e PostgreSQL com pgvector na porta 5433. As migrações são executadas automaticamente antes de iniciar a API.

Para aguardar os health checks, use `docker compose up -d --build --wait`. No PowerShell, copie o arquivo de ambiente com `Copy-Item .env.example .env` antes da primeira execução.

Para uma instalação demonstrativa em um banco dedicado, habilite explicitamente o perfil `demo`:

```bash
docker compose --profile demo up -d --build
docker compose logs seed
```

A carga usa somente os CSVs fictícios de `data/mock/`. Para repetir a carga sem duplicar processos, execute `docker compose run --rm seed`. A carga não faz parte da inicialização padrão.

As portas externas são configuráveis por `POSTGRES_HOST_PORT`, `API_HOST_PORT` e `FRONTEND_HOST_PORT`. Se alterar a porta da API, ajuste `NEXT_PUBLIC_API_URL` antes de reconstruir o frontend. Se alterar a porta do frontend, ajuste também `CORS_ORIGINS`.

## Publicação (HTTPS)
Banco, API e front só atendem em `127.0.0.1`. Para publicar, aponte o domínio para o servidor, abra as portas 80 e 443, defina `DOMINIO` no `.env` e use os dois arquivos em **todos** os comandos `up`:
```bash
docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
```
O Caddy emite e renova o certificado; a API fica em `https://DOMINIO/api`.

## Backup
O serviço `backup` grava o banco em `./backups` ao subir e a cada 24 h, mantendo 7 dias (`BACKUP_INTERVALO_S`, `BACKUP_DIAS`). Copie essa pasta para fora da máquina.

## Convenção de commits
`tipo(escopo): descrição` — tipos: `feat`, `fix`, `docs`, `test`, `chore`, `refactor`, `ci`.

## Banco e importação
```bash
docker compose run --rm migrate           # aplica migrações pendentes
docker compose logs migrate              # verifica o resultado das migrações
```
Contas: `licita_migrator` (migrações), `licita_app` (API) e `licita_readonly` (só `SELECT` em `v_processos`, usada pelo Text-to-SQL).

## Integração contínua

O workflow `.github/workflows/ci.yml` roda em pushes e pull requests. O backend usa Python 3.12, Ruff, Alembic e pytest com um PostgreSQL 16/pgvector isolado, além de publicar o XML de cobertura. O frontend usa Node.js 24, ESLint, TypeScript e Vitest. O pipeline também verifica o build das duas imagens Docker.

As imagens finais executam como usuários sem privilégios de root e contêm apenas dependências de execução. Para testes locais do backend, instale `pip install -e '.[dev]'` em um ambiente virtual, a partir de `backend/`, e execute `ruff check .` e `pytest --cov=app --cov-report=term-missing` com `DATABASE_URL` e `JWT_SECRET` apontando para uma configuração de teste. Use um banco isolado, migrado com `alembic upgrade head`, usando as credenciais de migração próprias dele.

Para executar a suíte sem PostgreSQL e sem serviços externos, use `pytest -m "not integration"` a partir de `backend/`. Ela inclui ETL, regras de negócio, autorização, validador SQL e testes com dependências simuladas. Os casos que requerem PostgreSQL/pgvector usam o marcador `integration` e podem ser selecionados com `pytest -m integration` no banco isolado.

## API pública (somente leitura)
`GET /processos`, `/processos/{modalidade}/{número}`, `/processos/exportar.csv`, `/kpis`, `/graficos/*` e `/filtros`. Contrato interativo em `/docs`.

## Assistente (Text-to-SQL)
Defina `LLM_API_KEY` (Google AI Studio) no `.env` e rode `docker compose up -d --build`. Rota: `POST /chat`. As perguntas são enviadas ao Google.
```bash
docker compose exec backend python -m app.ai.evals.avaliar          # sem IA: validador, banco e respostas
docker compose exec backend python -m app.ai.evals.avaliar --real   # chama o Gemini (consome cota)
```
Requer os dados de `data/mock` com `DATA_BASE=2026-12-01`.

## Documentos do assistente (RAG)
Rota pública: `POST /chat` (roteia dados × documentos) e `POST /chat/documentos` (só documentos). Tela admin: `/admin/documentos`. Os PDFs ficam em `data/documents/` (fora do Git); `manifesto.json` lista os autorizados (`publico: true`). O Administrador também envia PDFs por `POST /admin/documentos` (ver `/docs`).
Configure `CLOUDFLARE_ACCOUNT_ID` e `CLOUDFLARE_API_TOKEN` no `.env` para gerar embeddings com `@cf/google/embeddinggemma-2` (768 dimensões). O Gemini continua gerando as respostas.
```bash
docker compose up -d --build
docker compose cp data/documents/. backend:/tmp/docs/
docker compose exec backend python -m app.rag.cli /tmp/docs --cache-dir /tmp/rag-cache
```
O CLI reprocessa automaticamente os documentos indexados com outro modelo. A opção `--cache-dir` preserva lotes concluídos para retomar a ingestão após falhas e evitar consumo repetido. Os trechos e as perguntas documentais são enviados à Cloudflare para vetorização. O limiar `RAG_MAX_DISTANCIA` deve acompanhar a calibração do modelo.

## Administração (API)
```bash
# criar o Administrador (senha com 12+ caracteres)
docker compose exec -e ADMIN_EMAIL=voce@exemplo.com -e ADMIN_PASSWORD='sua-senha-longa' backend python -m app.cli_admin
```
| Rota | Descrição |
| --- | --- |
| `POST /auth/login` · `GET /auth/me` | Login do Administrador (JWT) |
| `POST /admin/importacoes` | Upload `.csv`/`.xlsx` (máx. `UPLOAD_MAX_MB`) |
| `POST /admin/importacoes/sincronizar` | Importa as abas da planilha pública do Google Sheets (`SHEETS_ID`, `SHEETS_GIDS`); um lote por aba; intervalo mínimo `SYNC_INTERVALO_S` |
| `GET /admin/importacoes` · `/{id}` | Histórico e detalhes |
| `GET /admin/importacoes/{id}/erros` | Erros por linha (`?formato=csv` para baixar) |

Documentação interativa em `/docs`.
