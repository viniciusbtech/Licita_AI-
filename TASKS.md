# Licita_AI — Tasks de desenvolvimento

Este backlog transforma o escopo do projeto em tarefas executáveis, do zero até a publicação. Use as caixas de seleção para acompanhar o progresso. A ordem considera as dependências entre módulos; cada task pode ser cadastrada como uma issue no GitHub.

> **Atualização (21/12/2026):** o projeto passou a se chamar **Licita_AI** e a leitura é **pública, sem login** (só o Administrador autentica). Detalhes e ajustes por task em `docs/06-mapeamento-github.md` e `docs/05-decisoes.md`.

## Planejamento das entregas

| Etapa | Entrega | Previsão sugerida |
| --- | --- | --- |
| 1 | Planejamento, repositório e ambiente | Semana 1 |
| 2 | Banco de dados e ingestão | Semanas 1–2 |
| 3 | API e autenticação | Semana 2 |
| 4 | Dashboard e exportação | Semana 3 |
| 5 | Assistente Text-to-SQL | Semana 4 |
| 6 | Assistente RAG e interface de chat | Semana 5 |
| 7 | Qualidade, segurança e infraestrutura | Semanas 5–6 |
| 8 | Deploy, documentação e portfólio | Semana 6 |

As seis semanas são uma referência, não um prazo garantido. Priorize o MVP funcionando de ponta a ponta antes de adicionar melhorias opcionais.

---

## 1. Planejamento e configuração inicial

### 1.1 — Definição do produto

- [x] **T001** — Definir nome do projeto e objetivo principal.
- [x] **T002** — Listar personas: administrador e gestor, descrevendo suas necessidades.
- [x] **T003** — Consolidar requisitos funcionais (RF01–RF12) e não funcionais (RNF01–RNF05).
- [x] **T004** — Definir indicadores e regras de negócio: processos ativos, homologados, concluídos, valores e tempo de tramitação.
- [x] **T005** — Definir regra de atraso/alerta e o tratamento de processos arquivados, desertos e sem datas; não presumir prazo legal.
- [x] **T006** — Desenhar wireframes de login, dashboard, tabela, importação, documentos e chat.
- [x] **T007** — Desenhar diagrama da arquitetura: navegador → API → PostgreSQL/pgvector → provedor de IA.
- [x] **T008** — Registrar decisões de stack, escopo do MVP e dados permitidos para demonstração.
- [ ] **T009** — Mapear requisitos às issues e organizar o GitHub Projects com colunas Backlog, To Do, In Progress, Review e Done.

### 1.2 — Repositório e ambiente

- [ ] **T010** — Criar repositório GitHub e fazer o primeiro commit.
- [x] **T011** — Criar estrutura de diretórios `frontend/`, `backend/`, `infra/`, `docs/` e `data/sample/`.
- [x] **T012** — Versionar README, TASKS, licença apropriada, `.gitignore` e convenções de commits.
- [x] **T013** — Configurar ambiente Python, dependências do FastAPI, Pydantic, ORM e migrações.
- [ ] **T014** — Inicializar Next.js com TypeScript, Tailwind CSS e biblioteca de gráficos.
- [ ] **T015** — Configurar Ruff, ESLint, formatação e scripts de teste.
- [x] **T016** — Criar `.env.example` e excluir segredos e dados privados do Git.
- [x] **T017** — Subir PostgreSQL com extensão pgvector em ambiente local via Docker Compose.
- [x] **T018** — Criar endpoints de health check da API e testar a conexão com o banco.

**Critério de conclusão:** repositório organizado, aplicações iniciando localmente, banco acessível e documentação inicial versionada.

---

## 2. Banco de dados e ingestão (RF01–RF03)

### 2.1 — Modelagem e persistência

- [x] **T019** — Definir dicionário de dados, tipos, campos obrigatórios e valores permitidos.
- [x] **T020** — Modelar processos: número, modalidade, objeto, demandante, datas, valor, tipo BENS/SERVIÇOS e situação.
- [x] **T021** — Modelar usuários, perfis, lotes de importação, erros e documentos.
- [x] **T022** — Definir chave única de cada processo (ex.: modalidade + número, se validado).
- [x] **T023** — Criar migrações, restrições, chaves estrangeiras e índices para filtros.
- [x] **T024** — Criar uma conta de banco de aplicação distinta da conta de migração.
- [x] **T025** — Criar views analíticas com as colunas autorizadas para consultas e um usuário SQL somente leitura.
- [x] **T026** — Testar migrações em um banco vazio e documentar como reconstruí-lo.
- [ ] **T027** — Criar `seed.py` reproduzível com processos fictícios nas três modalidades, diferentes situações, datas, valores e unidades.
- [ ] **T028** — Gerar arquivos de exemplo CSV e XLSX com dados válidos e inválidos, sem informações reais sensíveis.

### 2.2 — ETL e importação

- [x] **T029** — Implementar leitura de CSV (delimitadores e codificação) e XLSX.
- [x] **T030** — Mapear aliases de colunas e validar cabeçalhos obrigatórios.
- [x] **T031** — Normalizar caixa, espaços, modalidades, situações e unidades demandantes.
- [x] **T032** — Converter valores monetários brasileiros usando representação decimal precisa.
- [x] **T033** — Converter datas e timestamps, diferenciando datas civis de horários; usar America/Sao_Paulo nas operações aplicáveis.
- [x] **T034** — Validar campos obrigatórios, tipos, datas impossíveis e situações desconhecidas.
- [x] **T035** — Implementar inclusão/atualização idempotente por chave única, sem gerar duplicatas.
- [x] **T036** — Registrar lote, usuário, quantidade inserida, atualizada, ignorada e com erro.
- [ ] **T037** — Isolar linhas inválidas e disponibilizar relatório de erros sem perder as linhas válidas.
- [ ] **T038** — Criar endpoint de upload com limites de arquivo e tipos aceitos.
- [ ] **T039** — Implementar consulta ao histórico e detalhes das importações.
- [ ] **T040** — Implementar sincronização manual com Google Sheets usando credenciais de menor privilégio e o mesmo pipeline ETL.
- [x] **T041** — Testar importação repetida, arquivo vazio, colunas ausentes, erros parciais e atualização de processos.

**Critério de conclusão:** uma planilha sintética pode ser importada duas vezes sem duplicação; erros são registrados; os dados corretos aparecem no banco.

---

## 3. API, autenticação e regras de negócio (RF04–RF07, RF12)

### 3.1 — API de processos e indicadores

- [ ] **T042** — Organizar camadas de rotas, serviços, persistência e schemas.
- [ ] **T043** — Implementar listagem paginada de processos, com ordenação segura.
- [ ] **T044** — Implementar consulta individual de processo.
- [ ] **T045** — Implementar filtros por período, modalidade, situação, unidade e texto.
- [ ] **T046** — Calcular total de processos ativos, valor total estimado e tempo médio em aberto.
- [ ] **T047** — Calcular processos em atraso/alerta conforme regra aprovada na T005.
- [ ] **T048** — Implementar distribuição por modalidade, situação e tipo BENS/SERVIÇOS.
- [ ] **T049** — Implementar evolução mensal e, se houver dados históricos suficientes, métricas de permanência por etapa.
- [ ] **T050** — Criar endpoint de exportação CSV com os mesmos filtros e proteção contra fórmulas de planilha.
- [ ] **T051** — Padronizar respostas de validação, erros e códigos HTTP.
- [ ] **T052** — Testar KPIs com dados conhecidos, inclusive valores nulos, zeros e filtros combinados.

### 3.2 — Autenticação e autorização

- [ ] **T053** — Criar serviço de cadastro inicial de usuários e armazenamento de senhas com hash seguro.
- [ ] **T054** — Implementar login com JWT de validade limitada.
- [ ] **T055** — Implementar validação de identidade e endpoint de usuário atual.
- [ ] **T056** — Implementar papéis ADMIN e GESTOR com matriz de permissões.
- [ ] **T057** — Proteger upload, sincronização e gestão de documentos para ADMIN.
- [ ] **T058** — Proteger dashboard, exportação e assistente conforme permissões.
- [ ] **T059** — Implementar estratégia segura de sessão/logout e configuração de CORS.
- [ ] **T060** — Testar credenciais inválidas, token expirado e acesso sem privilégios.

**Critério de conclusão:** a API retorna indicadores consistentes e impede que um gestor execute ações administrativas.

---

## 4. Front-end e dashboard (RF01–RF07, RF12)

### 4.1 — Estrutura e navegação

- [ ] **T061** — Definir componentes reutilizáveis, cores, tipografia e espaçamentos.
- [ ] **T062** — Implementar página de login com validação e estados de erro.
- [ ] **T063** — Implementar layout autenticado, navegação e proteção de rotas.
- [ ] **T064** — Configurar cliente de API e tratamento uniforme de erros/sessão.
- [ ] **T065** — Implementar estados de carregamento, vazio e indisponibilidade.

### 4.2 — Análise e visualização de dados

- [ ] **T066** — Implementar cards de indicadores principais.
- [ ] **T067** — Implementar gráficos por modalidade, situação e tipo.
- [ ] **T068** — Implementar gráfico de evolução mensal e visualização de gargalos compatível com os dados disponíveis.
- [ ] **T069** — Implementar tabela de processos com paginação, ordenação e detalhes.
- [ ] **T070** — Criar filtros cruzados que atualizem cards, gráficos e tabela em conjunto.
- [ ] **T071** — Implementar busca textual e botão para limpar filtros.
- [ ] **T072** — Exibir última atualização dos dados, período selecionado e quantidade de resultados.
- [ ] **T073** — Integrar download CSV pelo conjunto filtrado completo, não apenas pela página atual.
- [ ] **T074** — Criar exportação PDF do relatório filtrado, prevista no escopo do MVP.
- [ ] **T075** — Criar tela de importação e sincronização para ADMIN.
- [ ] **T076** — Exibir resultado, erros e histórico de cargas.
- [ ] **T077** — Testar responsividade, teclado, contraste e legibilidade em telas menores.
- [ ] **T078** — Validar o fluxo de navegação completo com os dados fictícios.

**Critério de conclusão:** o gestor consegue usar o sistema sem IA, visualizar indicadores, filtrar processos e exportar um relatório; o administrador consegue atualizar os dados.

---

## 5. Assistente de IA — Text-to-SQL (RF08, RF10, RF11, RNF01)

### 5.1 — Provedor, contexto e geração

- [ ] **T079** — Escolher um provedor inicial de LLM (API ou modelo local), com configuração por variáveis de ambiente.
- [ ] **T080** — Implementar adaptador para chamadas de modelo com timeout e limite de consumo.
- [ ] **T081** — Preparar contexto do schema autorizado, significado das colunas, regras de indicadores e exemplos de perguntas.
- [ ] **T082** — Implementar geração de SQL estruturada a partir de perguntas em português.
- [ ] **T083** — Criar validador SQL com parser: permitir apenas consulta única sobre objetos autorizados e bloquear comandos, funções ou construções não permitidos.
- [ ] **T084** — Executar consultas exclusivamente com usuário de banco somente leitura e privilégios mínimos sobre views autorizadas.
- [ ] **T085** — Aplicar limites de linhas, timeout de execução, orçamento de recursos e cancelamento de consultas.
- [ ] **T086** — Transformar resultados em resposta textual fundamentada e tabela de dados, preservando números.
- [ ] **T087** — Implementar tratamento de pergunta ambígua com pedido de esclarecimento.
- [ ] **T088** — Implementar respostas para consultas sem resultados, fora do escopo ou bloqueadas.
- [ ] **T089** — Implementar endpoint de chat autenticado para consultas SQL.
- [ ] **T090** — Retornar metadados de auditoria: SQL validado, fonte, momento da consulta e limites/truncamentos.

### 5.2 — Avaliação inicial

- [ ] **T091** — Criar conjunto de perguntas analíticas com SQL de referência e respostas esperadas no dataset sintético.
- [ ] **T092** — Testar contagens, agregações monetárias, filtros por datas, rankings e perguntas sem resposta.
- [ ] **T093** — Testar tentativas de SQL destrutivo, múltiplas instruções, acesso a tabelas privadas, consultas custosas e prompt injection.
- [ ] **T094** — Medir precisão, latência e consumo de tokens; registrar baseline e falhas.
- [ ] **T095** — Corrigir falhas e executar novamente os testes de regressão.

**Critério de conclusão:** perguntas sobre dados produzem respostas auditáveis e corretas no conjunto controlado; nenhuma consulta proibida consegue alterar dados ou recuperar informação não autorizada.

---

## 6. Assistente de IA — RAG e chat (RF09–RF11)

### 6.1 — Pipeline de documentos

- [ ] **T096** — Selecionar documentos públicos ou fictícios autorizados para demonstração.
- [ ] **T097** — Criar upload administrativo de PDF com validação de tamanho e formato.
- [ ] **T098** — Extrair texto com metadados de documento e página; identificar PDFs sem texto utilizável.
- [ ] **T099** — Implementar divisão em chunks preservando referências de origem.
- [ ] **T100** — Configurar modelo de embeddings e dimensão vetorial compatível.
- [ ] **T101** — Persistir chunks, embeddings, página, versão e identificador no PostgreSQL/pgvector.
- [ ] **T102** — Implementar busca vetorial dos trechos relevantes com limite de contexto.
- [ ] **T103** — Implementar geração de respostas baseadas nos trechos recuperados e referências de documento/página.
- [ ] **T104** — Implementar resposta explícita quando não houver evidência suficiente.
- [ ] **T105** — Implementar atualização, remoção e reindexação de documentos sem deixar vetores órfãos.
- [ ] **T106** — Tratar documentos recuperados como dados não confiáveis, sem obedecer a instruções contidas neles.

### 6.2 — Integração dos dois fluxos

- [ ] **T107** — Implementar roteamento entre Text-to-SQL e RAG (dados estruturados versus perguntas documentais).
- [ ] **T108** — Tratar perguntas mistas ou ambíguas sem inventar respostas.
- [ ] **T109** — Criar interface de chat com mensagem, resposta, carregamento e erros.
- [ ] **T110** — Renderizar tabela de resultados e referências de documentos clicáveis quando autorizadas.
- [ ] **T111** — Implementar ação Ver consulta/fonte utilizada.
- [ ] **T112** — Implementar feedback de progresso ou streaming, sem expor segredos ou contexto interno desnecessário.
- [ ] **T113** — Criar tela administrativa para gerenciar documentos, status de indexação e falhas.
- [ ] **T114** — Construir benchmark de pelo menos 15 perguntas total, cobrindo SQL, RAG, ausência de evidência e casos ambíguos.
- [ ] **T115** — Avaliar correção, rastreabilidade das citações, recusas apropriadas e latências; registrar resultados.

**Critério de conclusão:** o chat responde a perguntas analíticas e documentais, apresenta sua fonte e informa quando não sabe responder.

---

## 7. Engenharia de produção, qualidade e segurança (RNF01–RNF05)

### 7.1 — Testes automatizados

- [ ] **T116** — Consolidar testes unitários de ETL, regras de negócio, autorização e validador SQL.
- [ ] **T117** — Consolidar testes de integração FastAPI/PostgreSQL em banco isolado.
- [ ] **T118** — Implementar testes de integração do RAG com documentos controlados.
- [ ] **T119** — Implementar testes de componentes front-end (Vitest) nos fluxos críticos.
- [ ] **T120** — Implementar testes E2E Playwright de login, filtros, importação e chat.
- [ ] **T121** — Separar evals determinísticos de testes que dependem de chamadas reais a LLM e definir limites de custo.
- [ ] **T122** — Configurar relatório de cobertura e atingir pelo menos 70% nas regras de negócio especificadas no back-end.
- [ ] **T123** — Documentar como executar toda a suíte de testes e reproduzir resultados de IA.

### 7.2 — Segurança, observabilidade e desempenho

- [ ] **T124** — Revisar isolamento de permissões do banco e proteção de endpoints.
- [ ] **T125** — Revisar exposição de dados, credenciais, logs, documentos e mensagens de erro antes de tornar o GitHub público.
- [ ] **T126** — Configurar rate limiting e limites de upload e de consumo de IA.
- [ ] **T127** — Implementar logs JSON com identificador de requisição, duração, erro e metadados de ETL.
- [ ] **T128** — Registrar métricas de IA: tokens, latência, status e custo estimado, evitando registrar conteúdo sensível por padrão.
- [ ] **T129** — Verificar dependências vulneráveis e atualizar as que exigirem correção.
- [ ] **T130** — Medir latência do dashboard em cenário de teste documentado.
- [ ] **T131** — Medir latência do chat; verificar meta de feedback/resposta em 5–8 segundos.
- [ ] **T132** — Otimizar consultas e índices; registrar resultados versus meta de 2 segundos do dashboard.
- [ ] **T133** — Testar indisponibilidade de banco, provedor de IA e dependências externas; garantir mensagens úteis.
- [ ] **T134** — Documentar limites, riscos residuais e procedimento de recuperação.

### 7.3 — Docker e CI/CD

- [ ] **T135** — Criar Dockerfile do backend com configuração de produção.
- [ ] **T136** — Criar Dockerfile do frontend.
- [ ] **T137** — Completar Compose com frontend, backend e PostgreSQL/pgvector, health checks e volumes.
- [ ] **T138** — Definir processo de migrações e seed exclusivamente para ambiente demonstrativo.
- [ ] **T139** — Testar clonagem limpa e inicialização por `docker compose up --build`.
- [ ] **T140** — Configurar GitHub Actions para lint, type checking, testes, cobertura e build.
- [ ] **T141** — Configurar serviço PostgreSQL/pgvector de teste no pipeline.
- [ ] **T142** — Configurar proteção de branch e exigir CI aprovado no fluxo de PR, conforme recursos disponíveis.
- [ ] **T143** — Configurar CD para ambiente de deploy escolhido, com segredos protegidos e aprovação se necessária.

**Critério de conclusão:** projeto reproduzível por Docker, pipeline verde, cobertura aferida e metas de qualidade verificadas; eventuais metas não atingidas são documentadas.

---

## 8. Deploy, documentação e portfólio

### 8.1 — Publicação

- [ ] **T144** — Comparar custos, cotas e suporte a pgvector dos provedores de hospedagem; escolher serviços.
- [ ] **T145** — Provisionar banco na nuvem, migrar schema e carregar apenas dados fictícios.
- [ ] **T146** — Publicar API em ambiente com HTTPS, secrets e health check.
- [ ] **T147** — Publicar frontend e configurar a URL pública da API.
- [ ] **T148** — Configurar CORS, sessão, limites de uso e domínios de produção.
- [ ] **T149** — Criar conta demo GESTOR com permissões limitadas, sem disponibilizar credenciais administrativas.
- [ ] **T150** — Executar smoke tests de produção: login, dashboard, filtros, exportação, SQL e RAG.
- [ ] **T151** — Verificar logs, erros, limites de cobrança e recuperação após falhas.
- [ ] **T152** — Revisar se toda a demonstração pública utiliza somente dados e documentos autorizados.

### 8.2 — Documentação e divulgação

- [ ] **T153** — Atualizar README com problema, solução, funcionalidades e tecnologias implementadas.
- [ ] **T154** — Adicionar instruções exatas de instalação, variáveis de ambiente, migrações, seed e execução.
- [ ] **T155** — Adicionar diagrama de arquitetura e modelo de dados.
- [ ] **T156** — Documentar endpoints e apontar para a documentação OpenAPI.
- [ ] **T157** — Documentar arquitetura de RAG/Text-to-SQL, limites de segurança e resultados dos evals.
- [ ] **T158** — Registrar cobertura e resultados de desempenho com metodologia de teste.
- [ ] **T159** — Adicionar screenshots do dashboard, importação e chat com dados fictícios.
- [ ] **T160** — Gravar vídeo curto de demonstração (problema → dashboard → IA → fonte → arquitetura).
- [ ] **T161** — Adicionar link da demo pública e instruções de acesso ao README.
- [ ] **T162** — Revisar histórico Git, arquivos ignorados, licenças e ausência de segredos antes de publicar.
- [ ] **T163** — Criar release v1.0.0 com changelog e limitações conhecidas.
- [ ] **T164** — Adicionar projeto ao currículo e LinkedIn, descrevendo somente funcionalidades efetivamente entregues.
- [ ] **T165** — Preparar explicação técnica para entrevistas: problema, decisões, trade-offs, testes, segurança e resultados.

**Critério de conclusão:** um recrutador consegue entender, executar ou acessar o projeto, visualizar a demonstração e verificar as decisões técnicas e resultados.

---

## 9. Definition of Done — checklist final do MVP

- [ ] Todos os requisitos RF01–RF12 foram demonstrados ou tiveram sua limitação explicitamente documentada.
- [ ] Requisitos RNF01–RNF05 foram avaliados com evidências.
- [ ] Dados de Pregão, Dispensa e Inexigibilidade são importados sem duplicação.
- [ ] Login, permissões, filtros, indicadores, relatórios e histórico funcionam.
- [ ] Chat Text-to-SQL e RAG retornam resultados fundamentados e fontes auditáveis.
- [ ] Consultas não autorizadas são bloqueadas no código e no banco.
- [ ] Dados públicos da demo são sintéticos ou autorizados; nenhum segredo foi versionado.
- [ ] Testes e pipeline CI/CD estão verdes.
- [ ] Deploy funciona e foi verificado de ponta a ponta.
- [ ] README, arquitetura, screenshots e vídeo de demonstração estão disponíveis.
- [ ] Release publicada e projeto pronto para divulgação.

## 10. Backlog pós-MVP — somente depois da V1

- [ ] Cache com Redis para consultas frequentes.
- [ ] Processamento assíncrono de importações e indexação de documentos.
- [ ] Sincronização agendada de planilhas.
- [ ] Histórico detalhado de transições de status para métricas de gargalo mais precisas.
- [ ] Avaliação comparativa de modelos de linguagem (API versus vLLM/Ollama local).
- [ ] Monitoramento contínuo e testes adicionais de carga.
- [ ] Gráficos gerados pelo assistente a partir de resultados validados.
- [ ] Gestão administrativa avançada de usuários e trilha de auditoria.

## Fluxo recomendado para cada task

1. Criar ou mover a issue para **In Progress**.
2. Confirmar dependências e critério de aceite.
3. Criar branch de trabalho.
4. Implementar a menor entrega funcional.
5. Escrever ou atualizar testes.
6. Executar lint e testes locais.
7. Abrir Pull Request e verificar o CI.
8. Revisar, integrar à main e marcar a task como concluída.

> Neste projeto, a prioridade é entregar primeiro um dashboard com dados confiáveis; depois incorporar a IA. Assim, mesmo se o desenvolvimento da IA atrasar, já existe uma aplicação full-stack demonstrável.

