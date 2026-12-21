# Licita_AI

Plataforma web **pública** para acompanhar processos de compras públicas (Pregão, Dispensa e Inexigibilidade) com dashboard e um assistente de IA em português (Text-to-SQL + RAG) que mostra a fonte de cada resposta.

> Em desenvolvimento. Os dados de demonstração são **fictícios** (`data/mock/`).

## Documentação
- [Produto e requisitos](docs/01-produto.md)
- [Indicadores e regras de negócio](docs/02-regras-de-negocio.md)
- [Wireframes](docs/03-wireframes.md) · [Arquitetura](docs/04-arquitetura.md) · [Decisões](docs/05-decisoes.md)
- [Tarefas](TASKS.md)

## Como rodar (desenvolvimento)
```bash
cp .env.example .env      # ajuste as senhas
docker compose up -d --build
curl localhost:8000/health
curl localhost:8000/health/db
```
API em http://localhost:8000 (docs em `/docs`). PostgreSQL com pgvector na porta 5433.

## Convenção de commits
`tipo(escopo): descrição` — tipos: `feat`, `fix`, `docs`, `test`, `chore`, `refactor`, `ci`.

## Banco e importação
```bash
docker compose exec backend alembic upgrade head            # cria tabelas, contas e a view v_processos
docker compose cp data/mock backend:/tmp/mock
docker compose exec backend python -m app.etl.cli /tmp/mock/*.csv   # importa; repetir não duplica
docker compose exec backend sh -c "ruff check . && pytest --cov=app"
```
Contas: `licita_migrator` (migrações), `licita_app` (API) e `licita_readonly` (só `SELECT` em `v_processos`, usada pelo Text-to-SQL).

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
