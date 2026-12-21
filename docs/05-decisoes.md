# Licita_AI — Registro de decisões (T008)

Formato curto de ADR. Status: **Aceita**, **Proposta** (precisa de confirmação) ou **Pendente**.

## ADR-001 — Nome do projeto: Licita_AI
**Status:** Aceita. Substitui "PRAD Insights AI". O documento `requisistosdoProjetos_prad.md` fica como histórico.

## ADR-002 — Leitura pública, sem login para consultar
**Status:** Aceita (decisão do autor).
**Contexto:** os dados de licitações são públicos; o objetivo é servir servidores, compradores e a população.
**Decisão:** dashboard, tabela, exportação e chat são abertos. Só a administração (importar, sincronizar, gerenciar documentos) exige login do Administrador.
**Consequências:**
- Sai o perfil GESTOR autenticado (RF12 muda). Entram **rate limit** (RF13) e **teto de custo de IA** (RNF06).
- Tarefas T053–T060 encolhem: só ADMIN, login + JWT + proteção das rotas de escrita.
- T149 (conta demo GESTOR) deixa de existir.
- O chat público é a maior superfície de ataque; as proteções em camadas estão em `04-arquitetura.md`.
- Condição: **só publicar dados que possam ser públicos.** Dados reais exigem autorização formal (ADR-005).

## ADR-003 — Stack
**Status:** Aceita, com o provedor de IA pendente.

| Camada | Escolha |
| --- | --- |
| Front-end | Next.js + TypeScript + Tailwind + Recharts |
| Back-end | Python + FastAPI + Pydantic |
| Banco | PostgreSQL + pgvector |
| ORM/migrações | SQLAlchemy 2 + Alembic |
| Testes | pytest (back), Vitest e Playwright (front) |
| Infra | Docker Compose, GitHub Actions |
| Deploy | Vercel (front); Render/Railway ou Cloud Run (API); Supabase ou Neon (banco) |
| Provedor de IA | **Gemini** (`gemini-3.5-flash-lite`; embeddings `gemini-embedding-2`, 768 dimensões), atrás de um adaptador. As perguntas dos usuários são enviadas ao Google. |

**Python:** o ambiente local tem 3.14; as imagens Docker usarão **3.12** para garantir pacotes compilados disponíveis.

## ADR-004 — Escopo do MVP
**Status:** Aceita.

**Entra:** ingestão CSV/XLSX e Google Sheets · dashboard com filtros · tabela · exportação CSV (PDF depois) · chat Text-to-SQL · RAG sobre PDFs · login do Administrador · testes, Docker, CI/CD e deploy.

**Fica fora:** integração com Compras.gov.br/SEI · escrita em processos oficiais · app mobile · contas de usuário final · Redis, processamento assíncrono e sincronização agendada (pós-MVP).

**Prioridade:** primeiro o dashboard com dados confiáveis, depois a IA. Se a IA atrasar, ainda há uma aplicação demonstrável.

## ADR-005 — Dados permitidos na demonstração
**Status:** Aceita.
- **Repositório e demo pública:** somente dados **sintéticos** (`seed.py`) e documentos **públicos** (por exemplo, a Lei 14.133/2021).
- **Dados reais:** só entram numa instância privada, ou na pública após **autorização formal** da instituição. Mesmo públicos, sem dados pessoais.
- **Nunca no Git:** planilhas reais, chaves de API, `.env`, credenciais do Google.
- A cada publicação, revisar se o que está exposto é permitido (T125, T152, T162).

## ADR-006 — Segurança do Text-to-SQL
**Status:** Aceita.
Duas barreiras independentes: (1) validador com parser no código; (2) usuário PostgreSQL somente leitura, restrito a views. A falha de uma não basta para comprometer os dados.

## ADR-007 — Alerta em vez de "atraso"
**Status:** Aceita. Não presumir prazo legal. O padrão é alerta de inatividade com limite configurável (15 dias). "Atraso" só existe se a tabela tiver data-limite. Ver `02-regras-de-negocio.md`.

## Decisões pendentes (dependem do autor)
1. Provedor de LLM e de embeddings.
2. Colunas e valores da tabela real.
3. Autorização para uso de dados reais.
4. Repositório GitHub: nome, visibilidade e licença.
