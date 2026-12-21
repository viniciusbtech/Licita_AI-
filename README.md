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
