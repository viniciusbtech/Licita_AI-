# Licita_AI — Arquitetura (T007)

## Visão geral

```mermaid
flowchart LR
    U[Navegador<br/>cidadão / servidor / gestor] -->|HTTPS| FE[Frontend<br/>Next.js + TypeScript]
    A[Administrador] -->|HTTPS + JWT| FE
    FE -->|REST/JSON| API[API FastAPI]

    subgraph Backend
      API --> RL[Rate limit<br/>+ teto de custo]
      API --> SVC[Serviços:<br/>KPIs · ETL · Chat]
      SVC --> VAL[Validador SQL<br/>parser, só SELECT]
    end

    SVC -->|conta app<br/>leitura/escrita| PG[(PostgreSQL<br/>+ pgvector)]
    VAL -->|conta somente leitura<br/>só views autorizadas| PG
    SVC -->|prompt + contexto| LLM[Provedor de IA<br/>LLM + embeddings]

    GS[Google Sheets / upload CSV·XLSX] -->|ETL| SVC
```

## Fluxos

### 1. Consulta ao dashboard (público)
Navegador → `GET /api/kpis?filtros` → serviço de KPIs → PostgreSQL (conta da aplicação, views analíticas) → JSON → gráficos.

### 2. Pergunta ao assistente — dados estruturados (Text-to-SQL)
1. Navegador → `POST /api/chat` (anônimo, sujeito a rate limit e teto diário).
2. O roteador classifica: dados estruturados ou documental.
3. O LLM recebe **apenas o schema das views autorizadas** e gera SQL estruturado.
4. O **validador** (parser) aceita só um `SELECT` sobre objetos permitidos e rejeita o resto.
5. A consulta roda com o **usuário PostgreSQL somente leitura**, com timeout e limite de linhas.
6. O LLM redige a resposta a partir do resultado; a API devolve texto, tabela e **metadados de auditoria** (SQL, momento, truncamento).

### 3. Pergunta documental (RAG)
1. Pergunta → embedding → busca vetorial no pgvector → melhores trechos.
2. O LLM responde **só com base nos trechos** e cita documento e página.
3. Sem evidência suficiente → resposta explícita de que não encontrou.
4. O texto dos documentos é tratado como **dado não confiável** (não vira instrução).

### 4. Importação (Administrador)
Upload ou Google Sheets → ETL (validação, normalização, upsert idempotente) → tabelas de processos + registro do lote e dos erros.

## Segurança em camadas (o chat é público)

| Camada | Proteção |
| --- | --- |
| Rede | HTTPS, CORS restrito ao domínio do frontend |
| Abuso | Rate limit por IP; teto diário de chamadas ao LLM; limite de tamanho de pergunta |
| Código | Validador SQL com parser: instrução única, só `SELECT`, lista de objetos permitidos |
| Banco | Usuário somente leitura, só em views autorizadas; `statement_timeout`; sem acesso às tabelas de usuários, lotes e documentos |
| Dados | Views expõem apenas colunas públicas; nada de dados pessoais |
| Prompt | Instruções do sistema fixas; documentos e resultados tratados como dados |
| Admin | Rotas de escrita exigem JWT de ADMIN; senha com hash |

## Contas de banco

| Conta | Uso | Privilégios |
| --- | --- | --- |
| `licita_migrator` | Migrações | DDL |
| `licita_app` | API (KPIs, ETL, admin) | CRUD nas tabelas da aplicação |
| `licita_readonly` | Agente Text-to-SQL | `SELECT` apenas nas views `v_*` |

## Estrutura do repositório (T011)

```
licita-ai/
├─ frontend/        Next.js + TypeScript + Tailwind + Recharts
├─ backend/         FastAPI, ETL, serviços de IA, testes (pytest)
├─ infra/           Docker, scripts de banco, configuração de CI
├─ docs/            produto, regras, wireframes, arquitetura, decisões
├─ data/sample/     CSV/XLSX sintéticos
├─ docker-compose.yml
└─ .github/workflows/ci.yml
```

## Pontos em aberto
- Provedor de LLM e de embeddings (define a dimensão vetorial) — ver ADR-003.
- Hospedagem do banco com pgvector (Supabase ou Neon).
