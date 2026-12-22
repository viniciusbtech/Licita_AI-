# Licita_AI — Contrato da API (v0.1)

Fonte da verdade técnica: `GET /openapi.json` (Swagger em `/docs`). Este documento resume o que o front-end precisa. Dono: **Claude-A**. Mudanças que quebrem o contrato são avisadas em `docs/coordenacao.md`.

- Base: `http://localhost:8000` (`NEXT_PUBLIC_API_URL`).
- **Leitura pública**, sem login. Só `/auth/*` e `/admin/*` exigem `Authorization: Bearer <token>` (ADMIN).
- Dados em JSON, UTF-8. Datas `AAAA-MM-DD`. **Valores monetários são números JSON** (ex.: `1250.5`), sem string nem notação científica.
- Os mesmos filtros valem para `/processos`, `/processos/exportar.csv`, `/kpis` e `/graficos/*`.

## Filtros (query string)

| Parâmetro | Tipo | Observação |
| --- | --- | --- |
| `data_inicio`, `data_fim` | data | Sobre a **data de abertura**; início ≤ fim |
| `modalidade` | repetível | `Pregão`, `Dispensa`, `Inexigibilidade` (aceita sem acento e em minúsculas) |
| `situacao` | repetível | Texto exato da situação, sem diferenciar maiúsculas |
| `grupo` | repetível | `EM_ANDAMENTO`, `HOMOLOGADO`, `CONCLUIDO`, `DESERTO`, `ARQUIVADO`, `DESCONHECIDO` |
| `demandante` | repetível | Ex.: `UNIDADE A` |
| `tipo` | repetível | `BENS` ou `SERVIÇOS` |
| `busca` | texto (≤ 100) | Procura em número, objeto e demandante; `%` e `_` são literais |
| `ativo`, `em_alerta` | booleano | |

"Repetível" = `?modalidade=Dispensa&modalidade=Pregão` (máximo 20 valores). Lembre de **codificar a URL** (`encodeURIComponent`).

## Endpoints públicos

### `GET /processos`
Parâmetros extras: `pagina` (≥ 1), `tamanho` (1–100, padrão 20), `ordenar_por`, `ordem` (`asc`|`desc`).
`ordenar_por`: `numero_processo`, `modalidade`, `demandante`, `situacao`, `valor_estimado`, `data_abertura` (padrão), `data_ultima_movimentacao`, `dias_sem_movimentacao`, `dias_em_aberto`. Valores nulos vão para o fim.

```json
{ "total": 300, "pagina": 1, "tamanho": 20, "itens": [ {
  "numero_processo": "MOCK-PE-0003/2026", "modalidade": "Pregão",
  "forma_contratacao": "Licitação", "objeto": "Licenciamento de software - fictício",
  "demandante": "UNIDADE B", "tipo": "SERVIÇOS",
  "valor_estimado": 553928.0, "valor_final": 520692.32,
  "situacao": "HOMOLOGADO", "grupo_situacao": "HOMOLOGADO", "ativo": false,
  "setor_atual": "ENCERRADO", "data_abertura": "2026-04-08", "data_publicacao": "2026-04-18",
  "data_entrada_etapa": "2026-07-01", "data_ultima_movimentacao": "2026-07-01",
  "data_encerramento": "2026-07-01", "dias_em_aberto": null, "dias_sem_movimentacao": null,
  "em_alerta": false, "dias_tramitacao": 84, "natureza_dados": "SINTÉTICO" } ] }
```
Campos que podem ser `null`: `valor_*`, `data_publicacao`, `data_entrada_etapa`, `data_ultima_movimentacao`, `data_encerramento`, `dias_*`.
`dias_em_aberto` e `dias_sem_movimentacao` só existem para processos **ativos**; `dias_tramitacao` só para os encerrados com data.

### `GET /processos/{modalidade}/{numero_processo}`
Detalhe. O número contém `/` e vai **sem codificar a barra**: `/processos/Pregão/MOCK-PE-0003/2026` (codifique só `Pregão`). Mesmo objeto do item acima. `404` se não existir.

### `GET /processos/exportar.csv`
Aceita os filtros, `ordenar_por` e `ordem`. Devolve o **resultado filtrado completo** (não só a página), até 50.000 linhas. CSV `;`, UTF-8 com BOM, valores `1250,00`, datas `dd/mm/aaaa`, texto iniciado por `= + - @` é neutralizado. Cabeçalhos: `X-Total-Exportado`, `X-Truncado`. Baixar com `<a href download>` ou `fetch` + blob.

### `GET /kpis`
```json
{ "total_processos": 300, "ativos": 208, "valor_total_estimado": 56309895.0,
  "valor_ativos": 46772219.0, "valor_final_total": 1469452.99,
  "tempo_medio_em_aberto_dias": 186.3, "mediana_em_aberto_dias": 192.0,
  "tempo_medio_tramitacao_dias": 58.8, "mediana_tramitacao_dias": 58.5,
  "em_alerta": 133, "alerta_dias": 15, "data_referencia": "2026-12-01",
  "por_grupo": { "EM_ANDAMENTO": 208, "HOMOLOGADO": 7, "CONCLUIDO": 37,
                 "DESERTO": 10, "ARQUIVADO": 38, "DESCONHECIDO": 0 },
  "sem_valor_estimado": 0, "ativos_sem_movimentacao": 0 }
```
As médias são `null` quando não há base de cálculo. `sem_valor_estimado` e `ativos_sem_movimentacao` dizem **quantos itens ficaram fora** de algum cálculo — exiba como aviso no cartão. "Em alerta" = ativo sem movimentação há mais de `alerta_dias` em relação a `data_referencia` (não é prazo legal).

### `GET /graficos/distribuicao?por=...`
`por`: `modalidade`, `situacao`, `tipo`, `demandante`, `grupo`, `setor`, `forma_contratacao`. Ordenado por quantidade.
```json
{ "por": "grupo", "itens": [ { "chave": "EM_ANDAMENTO", "quantidade": 208, "valor_estimado": 43217063.0 } ] }
```

### `GET /graficos/evolucao-mensal`
Processos **abertos** por mês; meses sem processos aparecem com zero.
```json
{ "itens": [ { "mes": "2026-01", "quantidade": 26, "valor_estimado": 4540210.0 } ] }
```

### `GET /graficos/etapas`
Gargalos: permanência **na etapa atual** dos processos ativos (não há histórico de transições).
```json
{ "data_referencia": "2026-12-01", "itens": [ { "situacao": "AJUSTES DEMANDANTE",
  "setor_atual": "DEMANDANTE", "quantidade": 52, "dias_medios_na_etapa": 22.4,
  "dias_maximo_na_etapa": 45, "em_alerta": 34 } ] }
```

### `GET /filtros`
Opções dos seletores e metadados (não recebe filtros).
```json
{ "modalidades": ["Dispensa","Inexigibilidade","Pregão"],
  "situacoes": [ { "situacao": "PGF", "grupo": "EM_ANDAMENTO" } ],
  "grupos": ["ARQUIVADO","CONCLUIDO"], "tipos": ["BENS","SERVIÇOS"],
  "demandantes": ["UNIDADE A"], "setores": ["CCL"],
  "periodo": { "inicio": "2026-01-01", "fim": "2026-10-27" }, "total_geral": 300,
  "ultima_atualizacao": "2026-12-21T16:40:12-03:00", "data_referencia": "2026-12-01",
  "alerta_dias": 15 }
```
Use `ultima_atualizacao` para "Dados atualizados em…".

## Administração (exige ADMIN)
| Método e rota | Descrição |
| --- | --- |
| `POST /auth/login` `{email, password}` | → `{access_token, token_type, expires_in}` |
| `GET /auth/me` | → `{email, role}` |
| `POST /admin/importacoes` | `multipart` campo `arquivo` (`.csv`/`.xlsx`, ≤ 10 MB) → `{lote_id, linhas_lidas, inseridos, atualizados, ignorados, com_erro}` |
| `POST /admin/importacoes/sincronizar` | Importa as 3 abas do Google Sheets → `{abas:[{gid, lote_id, status, ...}], linhas_lidas, inseridos, ...}`; `429` se repetido em < 30 s |
| `GET /admin/importacoes?pagina&tamanho` | Histórico de lotes |
| `GET /admin/importacoes/{id}` | Detalhe do lote |
| `GET /admin/importacoes/{id}/erros?formato=json\|csv` | Erros por linha |
| `POST /admin/documentos` | `multipart` campo `arquivo` (`.pdf`, ≤ `RAG_UPLOAD_MAX_MB`, 60 por padrão) → `202 {id, nome, acao, status, versao}`. `acao`: `criado`, `atualizado` (mesmo nome, conteúdo novo → sobe a `versao`), `reprocessado` ou `inalterado` (mesmo conteúdo). A indexação roda depois do `202`. `409` se o conteúdo já existe com outro nome ou se o documento está sendo indexado; `415` não é `.pdf`; `422` PDF inválido; `413` grande demais |
| `GET /admin/documentos` · `GET /admin/documentos/{id}` | `{id, nome, status, versao, paginas, trechos, tamanho_bytes, mensagem, atualizado_em}`. `status`: `INDEXANDO`, `INDEXADO`, `SEM_TEXTO` (PDF escaneado), `FALHOU` (veja `mensagem`) |
| `POST /admin/documentos/{id}/reindexar` | Gera os vetores de novo a partir dos trechos salvos → `202` |
| `DELETE /admin/documentos/{id}` | Remove o documento e todos os seus vetores → `204` |

## Erros (padrão único)
```json
{ "detail": "mensagem legível", "codigo": "validacao" }
```
Validação inclui a lista de campos (sem ecoar o valor enviado):
```json
{ "detail": "parâmetros inválidos", "codigo": "validacao",
  "erros": [ { "campo": "tamanho", "mensagem": "Input should be less than or equal to 100" } ] }
```
| HTTP | `codigo` |
| --- | --- |
| 401 | `nao_autenticado` (token ausente, inválido ou expirado) |
| 403 | `sem_permissao` |
| 404 | `nao_encontrado` |
| 413 / 415 | `arquivo_grande` / `tipo_nao_suportado` |
| 422 | `validacao` |
| 429 | `limite_excedido` (header `Retry-After`) |
| 502 / 503 | `falha_externa` / `indisponivel` |
| 500 | `erro_interno` (sem detalhes internos) |

## Identificador de requisição
Toda resposta traz `X-Request-ID`, o mesmo que aparece nos logs JSON da API (`docker compose logs backend`). Informe-o ao relatar um erro.

## Limite de requisições por IP
Janela deslizante; acima do teto a API responde `429` (`limite_excedido`) com `Retry-After` em segundos.

| Rotas | Padrão | Variável |
| --- | --- | --- |
| `POST /chat` e `/chat/documentos` (contador único) | 10/min e 50/dia | `LIMITE_CHAT_MIN`, `LIMITE_CHAT_DIA` |
| `POST /auth/login` | 10 a cada 5 min | `LIMITE_LOGIN_5MIN` |
| `/processos/exportar.csv` | 10/min | `LIMITE_EXPORTAR_MIN` |
| Demais rotas (menos `/health*` e `OPTIONS`) | 300/min | `LIMITE_GERAL_MIN` |

Os contadores ficam em memória (um processo de API; zeram ao reiniciar). Atrás de proxy, defina `FORWARDED_ALLOW_IPS`, senão todos os visitantes contam como o IP do proxy.

## Chat (Claude-B)
`POST /chat` é público. Corpo: `{"pergunta": "..."}` (3 a 500 caracteres; nenhum outro campo). Cada pergunta é independente (sem histórico).

```json
{ "status": "ok",
  "resposta": "Pregões em andamento: 70.",
  "tabela": { "colunas": ["quantidade"], "linhas": [[70]] },
  "auditoria": { "sql": "SELECT COUNT(*) AS quantidade FROM v_processos WHERE ...",
    "fonte": "v_processos", "consultado_em": "2026-12-21T16:40:12-03:00",
    "limite_linhas": 100, "truncado": false, "timeout_ms": 5000,
    "modelo": "gemini-3.5-flash-lite", "tokens_entrada": 900, "tokens_saida": 60,
    "latencia_llm_ms": 800 } }
```
(Números do exemplo são ilustrativos.)

| `status` | `tabela` | `auditoria` | Quando |
| --- | --- | --- | --- |
| `ok` | sim | sim | Há resultado |
| `sem_resultado` | não | sim | Consulta válida sem dados |
| `esclarecer` | não | não | Pergunta ambígua; `resposta` é a pergunta de volta |
| `fora_do_escopo` | não | não | Não se responde com os dados de processos |
| `bloqueada` | não | não | Consulta recusada ou cancelada por tempo |
| `respondida` | não | não (`auditoria_documental`) | Pergunta **documental**: o assistente encaminhou ao RAG e há resposta com `referencias` |
| `sem_evidencia` | não | não (`auditoria_documental`) | Pergunta documental sem base nos PDFs cadastrados |

**Roteamento (`POST /chat`)**: o modelo classifica a pergunta em dados (SQL), documental (RAG), ambígua, mista ou fora do escopo. Pergunta **mista** (dados + documentos na mesma frase) não é respondida pela metade: devolve `esclarecer` pedindo duas perguntas. Nas respostas documentais, `referencias` (`[{documento, pagina, trecho, url?}]`, `url` ausente enquanto os PDFs não forem públicos) e `auditoria_documental` ficam preenchidos; nas demais, `referencias` é `[]`.

`colunas` são apelidos escolhidos a cada consulta (não são fixos). Em `linhas`, valores são números, datas `AAAA-MM-DD`, ausentes `null`. `resposta` é texto puro (não renderizar como HTML).

Erros no padrão da API: `422` entrada inválida, `429` teto diário do assistente, `503` IA ou banco indisponível.

### `POST /chat/documentos` (RAG)
Público, mesmo corpo de `POST /chat`. Responde só com base nos PDFs cadastrados e cita documento e página.

```json
{ "status": "respondida",
  "resposta": "A inexigibilidade é cabível quando há inviabilidade de competição ...",
  "referencias": [ { "documento": "L14133.pdf", "pagina": 31, "trecho": "Art. 74. É inexigível ..." } ],
  "auditoria": { "consultado_em": "2026-12-21T16:40:12-03:00", "trechos_recuperados": 6,
    "melhor_distancia": 0.21, "modelo": "gemini-3.5-flash-lite", "tokens_entrada": 2100, "tokens_saida": 120 } }
```
| `status` | `referencias` | Quando |
| --- | --- | --- |
| `respondida` | ≥ 1 | Há trechos próximos o bastante e o modelo citou ao menos um deles |
| `sem_evidencia` | vazia | Nenhum trecho próximo, modelo sem base ou resposta sem citação válida; `resposta` diz que não encontrou |

`documento` e `pagina` vêm do banco, nunca do texto do modelo. `trecho` é um resumo de até 280 caracteres do texto citado. `melhor_distancia` é a distância de cosseno (0 = idêntico). Erros: `422`, `429`, `503`, como em `/chat`.
