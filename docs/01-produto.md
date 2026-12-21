# Licita_AI — Definição do produto (T001–T003)

## T001 — Nome e objetivo

**Nome:** Licita_AI

**Objetivo:** plataforma web **pública** que permite a qualquer pessoa — servidor, comprador ou cidadão — acompanhar processos de compras públicas (Pregão, Dispensa e Inexigibilidade) e fazer perguntas em português a um assistente de IA que consulta as tabelas e os documentos e responde com a fonte à vista.

**Princípios**
1. **Dados públicos, acesso público:** sem login para consultar, filtrar, exportar e perguntar.
2. **Somente leitura:** o sistema não altera processos oficiais.
3. **Resposta auditável:** toda resposta da IA mostra o SQL ou o trecho de documento que a originou.
4. **Sem invenção:** se não há dado, a IA diz que não encontrou.
5. **Dados de demonstração sintéticos** até haver autorização explícita para publicar dados reais.

> **Mudança em relação ao documento original** (`requisistosdoProjetos_prad.md`): o escopo original previa login com perfis ADMIN/GESTOR. Aqui o acesso de leitura é público; só a administração de dados é restrita. Ver `05-decisoes.md` (ADR-002).

## T002 — Personas

Todas as personas de leitura usam as mesmas telas e o mesmo assistente. Muda o tipo de pergunta, não o acesso.

| Persona | Acesso | Quem é | O que precisa | Exemplos de pergunta à IA |
| --- | --- | --- | --- | --- |
| **Cidadão** | Público | Qualquer pessoa interessada em transparência | Saber quanto, com quem e como o dinheiro público é gasto, em linguagem simples | "Quanto foi gasto em dispensas este ano?" · "Quais compras de TI estão em andamento?" |
| **Gestor** | Público | Dirigente que acompanha o andamento geral | Visão consolidada, gargalos, processos parados, valores por modalidade | "Quais dispensas estão paradas há mais de 15 dias?" · "Qual o valor total por modalidade neste trimestre?" |
| **Comprador / Servidor** | Público | Quem conduz os processos no dia a dia | Localizar um processo, ver sua situação, comparar com outros e tirar dúvidas de procedimento | "Em que situação está o processo 123/2026?" · "Quais documentos exige uma inexigibilidade?" (RAG) |
| **Administrador** | Restrito | Quem mantém a base | Importar planilhas, sincronizar Google Sheets, ver erros de carga, gerenciar documentos do RAG | — (não usa o chat para administrar) |

O **Administrador** é a única persona autenticada. Autenticação mínima, apenas para as rotas de escrita (ADR-002).

## T003 — Requisitos consolidados

Os IDs do documento original foram mantidos para preservar a rastreabilidade com `TASKS.md`. O que mudou está indicado.

### Requisitos funcionais

| ID | Requisito | Mudança |
| --- | --- | --- |
| RF01 | Upload de `.csv`/`.xlsx` e sincronização com Google Sheets (somente Administrador). | — |
| RF02 | Validação e limpeza (ETL): colunas obrigatórias, moeda e datas BR, fuso `America/Sao_Paulo`; linhas inválidas vão para log sem interromper a carga. | — |
| RF03 | Cada importação gera um lote: data/hora, inseridos/atualizados/ignorados/com erro e responsável. | — |
| RF04 | KPIs: processos ativos, valor total estimado, tempo médio em aberto, processos em alerta. | **Público** |
| RF05 | Gráficos: modalidade, situação/etapa, evolução mensal, tipo BENS/SERVIÇOS. | **Público** |
| RF06 | Filtros cruzados (período, modalidade, situação, unidade, texto) sobre KPIs, gráficos e tabela. | **Público** |
| RF07 | Exportação CSV do filtro atual (PDF como item posterior dentro do MVP). | **Público**, com limite de linhas e proteção contra injeção de fórmulas |
| RF08 | Text-to-SQL: pergunta em português → `SELECT` validado → resposta + tabela. | **Público**, com limite de uso |
| RF09 | RAG sobre PDFs (manuais, Lei 14.133/2021) com citação de documento e página. | Gestão de documentos só pelo Administrador |
| RF10 | Botão "Ver consulta/fonte utilizada" em toda resposta da IA. | — |
| RF11 | Guardrails: sem dados ou fora de escopo → a IA diz que não encontrou, sem inventar números. | — |
| RF12 | ~~Login JWT com ADMIN e GESTOR.~~ **Autenticação apenas do Administrador** para rotas de escrita. Leitura é anônima. | **Alterado** |
| RF13 | **Novo:** limite de requisições por IP/janela (rate limit) em rotas públicas, em especial o chat. | **Novo** |

### Requisitos não funcionais

| ID | Requisito | Mudança |
| --- | --- | --- |
| RNF01 | O agente SQL usa um usuário PostgreSQL só com `SELECT` em views autorizadas, além do validador no código. | Reforçado: como o chat é público, é a principal superfície de ataque |
| RNF02 | Dashboard em menos de 2 s; IA com feedback visual em 5–8 s. | — |
| RNF03 | Sem dados pessoais ou sigilosos no repositório; `seed.py` gera dataset sintético. Dados reais só com autorização. | — |
| RNF04 | Logs JSON: requisições, erros de ETL, latência e tokens do LLM. | — |
| RNF05 | Cobertura mínima de 70% nas regras de negócio do back-end. | — |
| RNF06 | **Novo:** controle de custo da IA — teto diário de chamadas ao LLM, para o chat público não gerar custo ilimitado. | **Novo** |
| RNF07 | **Novo:** acessibilidade básica (teclado, contraste, responsivo), já que o público é amplo. | **Novo** |

## Fora do escopo do MVP

- Integração direta com Compras.gov.br / SEI.
- Qualquer escrita em processos oficiais.
- App mobile nativo.
- Contas de usuário, favoritos, alertas por e-mail (pós-MVP).
