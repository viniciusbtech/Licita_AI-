# PRAD Insights AI

Plataforma web de monitoramento e consulta inteligente de processos de compras públicas, com dashboard interativo e inteligência artificial aplicada (RAG + Text-to-SQL).

> Documento de escopo e requisitos — projeto de portfólio.

## 1. Nome e Visão do Projeto

* **Nome sugerido:** **PRAD Insights AI** (ou *LicitaIntel*)
* **Problema que resolve:** Gestores e servidores da Pró-Reitoria de Administração precisam acompanhar o andamento, prazos, gargalos e valores de processos de licitação (**Pregão**, **Dispensa** e **Inexigibilidade**). Hoje, cruzar dados de planilhas e dashboards estáticos exige conhecimento técnico em filtros ou intervenção manual de quem mantém o painel.
* **Solução:** Uma plataforma web moderna que centraliza os dados de compras públicas, exibe indicadores em tempo real e oferece um **assistente de IA em linguagem natural**. A gestora pode perguntar coisas como *"Quais dispensas estão paradas há mais de 15 dias?"* ou *"Qual o valor total licitado por modalidade neste trimestre?"* e receber a resposta exata com base nos dados, acompanhada da tabela/gráfico correspondente e citação da fonte.

---

## 2. Escopo do Projeto

### O que ENTRA no MVP (V1)

* Ingestão automatizada de planilhas (`.csv`, `.xlsx` ou sincronização via Google Sheets API) para um banco de dados relacional.
* Dashboard interativo com KPIs principais (tempo médio de tramitação, volume por modalidade, status dos processos, gargalos).
* **Assistente de IA (RAG + Text-to-SQL)** para consultas em linguagem natural sobre os dados de compras e regras/manuais de licitação.
* Autenticação e controle de acesso básico (Admin / Gestor).
* Exportação de relatórios filtrados em CSV/PDF.
* Pipeline completo de **testes automatizados, containerização (Docker), CI/CD e deploy em nuvem**.

### O que FICA FORA do MVP (Evitar *scope creep*)

* Integração direta com o sistema oficial de compras do Governo Federal (Compras.gov.br / SEI) via scraping complexo.
* Escrita ou alteração de processos oficiais (o sistema é **somente leitura** e inteligência analítica).
* Aplicativo mobile nativo (a interface web responsiva resolve).

---

## 3. Arquitetura e Stack Tecnológica

| Camada | Tecnologia Recomendada | Justificativa de Mercado |
| --- | --- | --- |
| **Front-end** | **Next.js (React) + TypeScript** + Tailwind CSS + Recharts | Padrão de mercado para apps full-stack, tipagem forte e ótimos componentes de gráficos. |
| **Back-end (API)** | **Python + FastAPI** + Pydantic | Rápido, tipado, gera documentação OpenAPI/Swagger automática e é líder absoluto para integrar IA e dados. |
| **Banco de Dados** | **PostgreSQL** + **pgvector** | Um único banco robusto para dados relacionais (processos) **e** vetores (embeddings para RAG). |
| **Camada de IA** | **OpenAI API ou Google Gemini API** (ou **vLLM** / Ollama local) + LangChain ou SDK nativo | Permite demonstrar *Function Calling*, *Text-to-SQL* seguro (read-only) e *RAG* sobre documentos. |
| **Cache / Fila (Opcional V2)** | Redis | Cache de consultas frequentes para reduzir custo de tokens e latência. |
| **Testes** | **Pytest** (back-end/IA) + **Vitest / Playwright** (front-end/E2E) | Garante confiabilidade e cobre um dos maiores diferenciais pedidos para júnior/estágio. |
| **Infra & Deploy** | **Docker + Docker Compose**, **GitHub Actions** (CI/CD), **Render / Railway / AWS / Google Cloud Run** + **Vercel** (front) | Mostra que você sabe tirar o código do `localhost` e manter em produção. |

---

## 4. Requisitos Funcionais (RF)

### Módulo de Dados e Ingestão

* **RF01 — Upload e Sincronização:** O administrador pode fazer upload de planilhas (`.xlsx`/`.csv`) ou acionar a sincronização com uma planilha do Google Sheets.
* **RF02 — Validação e Limpeza (ETL):** O sistema deve validar colunas obrigatórias (número do processo, modalidade, objeto, valor estimado, data de abertura, setor atual, status), padronizar datas no fuso `America/Sao_Paulo` e registrar erros de linhas inválidas em um log sem quebrar a importação inteira.
* **RF03 — Versionamento de Carga:** Cada importação gera um registro com data/hora, quantidade de processos atualizados e usuário responsável.

### Módulo de Dashboard e Filtros

* **RF04 — Visão Geral (KPIs):** Exibir cartões com total de processos ativos, valor total estimado, tempo médio em aberto e processos em atraso/alerta.
* **RF05 — Gráficos Interativos:** Distribuição por modalidade (**Pregão**, **Dispensa**, **Inexigibilidade**), funil por status/etapa e evolução mensal de demandas.
* **RF06 — Filtros Cruzados:** Permitir filtrar dashboard e tabela simultaneamente por período, modalidade, status, unidade requisitante e busca textual.
* **RF07 — Exportação:** Permitir baixar a visão filtrada atual em `.csv`.

### Módulo de IA Conversacional (O Diferencial)

* **RF08 — Consulta em Linguagem Natural (Text-to-SQL):** O usuário envia uma pergunta em português. O agente converte a intenção em uma query SQL **somente leitura (`SELECT`)**, executa no PostgreSQL e devolve uma resposta clara + a tabela com os dados encontrados.
* **RF09 — Consulta a Documentos (RAG):** O sistema permite indexar PDFs de manuais internos, checklists de licitação ou trechos da Nova Lei de Licitações (Lei 14.133/2021) usando `pgvector`, respondendo dúvidas de procedimento com **citação do documento/página**.
* **RF10 — Transparência e Confiança:** Toda resposta da IA deve exibir um botão *"Ver consulta/fonte utilizada"* (mostrando o SQL gerado ou o trecho do documento) para que a gestora possa auditar o resultado.
* **RF11 — Guardrails contra Alucinação:** Caso a pergunta não tenha dados suficientes no banco ou fuja do escopo de compras públicas, a IA deve informar explicitamente que não encontrou dados, sem inventar números.

### Módulo de Autenticação e Segurança

* **RF12 — Autenticação JWT:** Login seguro com dois perfis: `ADMIN` (importa dados, gerencia documentos do RAG) e `GESTOR` (visualiza dashboards e usa a IA).

---

## 5. Requisitos Não Funcionais (RNF)

* **RNF01 — Segurança na IA (SQL Injection & Read-Only):** A conexão de banco usada pelo agente Text-to-SQL deve usar um usuário do PostgreSQL com permissão **estrita de `SELECT`**, bloqueando `DROP`, `DELETE`, `UPDATE` ou `INSERT` por validação no código e no próprio banco.
* **RNF02 — Desempenho:** As telas de dashboard e filtros devem responder em **menos de 2 segundos**; respostas da IA com streaming ou feedback visual claro em até **5–8 segundos**.
* **RNF03 — Privacidade e LGPD:** O projeto público no GitHub **nunca** deve conter dados reais sensíveis, nomes pessoais ou valores sigilosos da UFPI. Deve existir um script (`seed.py`) gerando um **dataset sintético realista** para demonstração.
* **RNF04 — Observabilidade:** Logs estruturados em JSON para requisições da API, erros de ETL e tempo/custo de chamadas ao LLM (latência e tokens).
* **RNF05 — Qualidade e Cobertura:** Cobertura mínima de **70%+** nas regras de negócio do back-end (ETL, validações SQL e rotas principais).

---

## 6. Estratégia de Testes

1. **Testes Unitários (`pytest`):** Testar limpeza de datas/moedas brasileiras (`R$ 1.250,00` -> `1250.00`), validação do schema da planilha e o filtro de segurança que bloqueia comandos SQL perigosos.
2. **Testes de Integração (`pytest` + TestClient):** Testar o fluxo completo de upload de planilha -> gravação no PostgreSQL -> consulta nos endpoints de KPIs.
3. **Testes de Avaliação de IA (Evals):** Criar um arquivo com 15 perguntas-chave e respostas esperadas para validar automaticamente se o agente Text-to-SQL/RAG está acertando as métricas (ex.: *"Quantos pregões estão em aberto?"*).
4. **Testes E2E (`Playwright`):** 2 ou 3 fluxos críticos no front-end: login, aplicar filtro no dashboard e enviar uma pergunta no chat.

---

## 7. Deploy e CI/CD

* **Docker Compose (`docker-compose.yml`):** Qualquer recrutador consegue subir front-end, back-end e PostgreSQL + pgvector com um único comando `docker compose up`.
* **GitHub Actions (`.github/workflows/ci.yml`):** A cada Pull Request ou push na `main`, roda automaticamente:
  1. Lint/Formatação (`ruff` no Python, `eslint` no TypeScript).
  2. Testes unitários e de integração.
  3. Build das imagens Docker.

* **Produção na Nuvem:**
  * Front-end na **Vercel** (deploy contínuo gratuito).
  * Back-end na **Render**, **Railway** ou **Google Cloud Run**.
  * Banco PostgreSQL + `pgvector` no **Supabase** ou **Neon** (ambos possuem plano gratuito excelente).

---

## 8. Roteiro de Entrega em 4 Fases (Roadmap)

1. **Fase 1 — Fundação (Semana 1–2):** Modelagem do banco PostgreSQL, script `seed.py` com dados sintéticos, API FastAPI (CRUD/KPIs + upload de planilha) e testes unitários do ETL.
2. **Fase 2 — Dashboard Front-end (Semana 3):** Interface Next.js + TypeScript com login, cartões de KPI, gráficos, filtros e tabela exportável.
3. **Fase 3 — Inteligência Artificial (Semana 4–5):** Implementar o agente Text-to-SQL seguro (com usuário read-only), o RAG com `pgvector` para manuais/PDFs e a tela de chat com botão de auditoria da query.
4. **Fase 4 — Engenharia de Produção (Semana 6):** Docker Compose, GitHub Actions, testes E2E, deploy na nuvem e um `README.md` com GIF/vídeo de demonstração, diagrama de arquitetura e link ao vivo.

