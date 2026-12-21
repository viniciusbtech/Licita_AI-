# Licita_AI — Wireframes (T006)

Como a leitura é pública, **não há tela de login para o público**. As telas são:

| # | Rota | Acesso | Tela |
| --- | --- | --- | --- |
| 1 | `/` | Público | Dashboard (KPIs, gráficos, filtros) |
| 2 | `/processos` | Público | Tabela de processos + detalhe |
| 3 | `/assistente` | Público | Chat com a IA |
| 4 | `/admin/login` | Restrito | Login do Administrador |
| 5 | `/admin/importacao` | Admin | Importação, sincronização e histórico |
| 6 | `/admin/documentos` | Admin | Documentos do RAG |

Navegação superior: **Painel · Processos · Assistente** (e um link discreto "Administração" no rodapé).

---

## 1. Dashboard `/`

```
┌──────────────────────────────────────────────────────────────────────┐
│ Licita_AI     Painel   Processos   Assistente            [☀/🌙]       │
├──────────────────────────────────────────────────────────────────────┤
│ Dados atualizados em 21/12/2026 14:32 · 1.248 processos no filtro    │
├──────────────────────────────────────────────────────────────────────┤
│ Período [01/01–31/12 ▾] Modalidade [Todas ▾] Situação [Todas ▾]      │
│ Unidade [Todas ▾]  Buscar [__________🔍]            [Limpar filtros] │
├──────────────┬──────────────┬──────────────┬─────────────────────────┤
│ ATIVOS       │ VALOR TOTAL  │ TEMPO EM     │ EM ALERTA               │
│ 312          │ R$ 48,2 mi   │ ABERTO       │ 47                      │
│              │ 12 sem valor │ 38 dias (méd)│ parados > 15 dias       │
├──────────────┴───────┬──────┴──────────────┴─────────────────────────┤
│ Por modalidade       │ Por situação (funil)                          │
│  [barras/rosca]      │  [barras horizontais]                         │
├──────────────────────┴───────────────────────────────────────────────┤
│ Evolução mensal de processos abertos            [linha/barras]        │
├──────────────────────────────────────────────────────────────────────┤
│ Valor por tipo (BENS / SERVIÇOS)      [Exportar CSV] [Exportar PDF]   │
└──────────────────────────────────────────────────────────────────────┘
```

- Todos os filtros atualizam cartões, gráficos e tabela juntos.
- Cada cartão mostra um aviso "N fora do cálculo" quando faltam dados (ver `02-regras-de-negocio.md`).
- O estado do filtro vai na URL, para o link ser compartilhável.

## 2. Tabela de processos `/processos`

```
┌──────────────────────────────────────────────────────────────────────┐
│ (mesma barra de filtros do painel)                [Exportar CSV]      │
├────────┬───────────┬──────────────────┬─────────┬───────────┬────────┤
│ Nº  ▲▼ │ Modalid.  │ Objeto           │ Unidade │ Valor  ▲▼ │ Situa. │
├────────┼───────────┼──────────────────┼─────────┼───────────┼────────┤
│ 12/26  │ Dispensa  │ Material de ...  │ DTI     │ 12.500,00 │ ● Alert│
│ 45/26  │ Pregão    │ Serviço de ...   │ DAF     │ 380.000   │ ● Ativo│
│ ...                                                                   │
├──────────────────────────────────────────────────────────────────────┤
│ « ‹  1 2 3 … 25  › »        20 por página ▾       1.248 resultados    │
└──────────────────────────────────────────────────────────────────────┘
   Clique na linha → painel lateral com os detalhes do processo
```

Situação usa **ícone/texto além da cor** (acessibilidade).

## 3. Assistente `/assistente`

```
┌──────────────────────────────────────────────────────────────────────┐
│ Pergunte sobre as compras públicas                                    │
│ Sugestões: [Dispensas paradas há +15 dias] [Valor por modalidade]     │
│            [O que exige uma inexigibilidade?]                         │
├──────────────────────────────────────────────────────────────────────┤
│                                  ┌────────────────────────────────┐  │
│                                  │ Quais dispensas estão paradas? │  │
│                                  └────────────────────────────────┘  │
│ ┌──────────────────────────────────────────────────────────────────┐ │
│ │ Há 14 dispensas sem movimentação há mais de 15 dias.             │ │
│ │ ┌──────┬────────────────┬───────────┬───────────┐                │ │
│ │ │ Nº   │ Objeto         │ Unidade   │ Dias      │                │ │
│ │ └──────┴────────────────┴───────────┴───────────┘                │ │
│ │ [▸ Ver consulta/fonte utilizada]                                 │ │
│ │   SELECT ... FROM v_processos WHERE ...   · 14 linhas · 21/12    │ │
│ └──────────────────────────────────────────────────────────────────┘ │
│ ┌──────────────────────────────────────────────────────────────────┐ │
│ │ Não encontrei dados para responder isso.  (guardrail)            │ │
│ └──────────────────────────────────────────────────────────────────┘ │
├──────────────────────────────────────────────────────────────────────┤
│ [ Escreva sua pergunta...                                  ] [Enviar]│
│ A IA pode errar. Confira a fonte. Limite: 20 perguntas/hora.         │
└──────────────────────────────────────────────────────────────────────┘
```

Estados: carregando ("Consultando os dados…" com progresso/streaming), erro, limite de uso atingido, sem resultado, pergunta ambígua (a IA pede esclarecimento). Respostas documentais mostram a citação "Lei 14.133/2021, p. 12" e o trecho.

## 4. Login do Administrador `/admin/login`

```
┌──────────────────────────────┐
│ Administração Licita_AI      │
│ E-mail  [__________________] │
│ Senha   [__________________] │
│ [Entrar]                     │
│ (mensagem de erro genérica)  │
└──────────────────────────────┘
```

## 5. Importação `/admin/importacao`

```
┌──────────────────────────────────────────────────────────────────────┐
│ Importar dados                                                        │
│ ┌────────────────────────────┐   ┌────────────────────────────────┐  │
│ │ Arraste .csv/.xlsx aqui    │   │ Sincronizar Google Sheets      │  │
│ │ (máx. 10 MB)  [Escolher]   │   │ [Sincronizar agora]            │  │
│ └────────────────────────────┘   └────────────────────────────────┘  │
├──────────────────────────────────────────────────────────────────────┤
│ Histórico de cargas                                                   │
│ Data/hora     │ Origem  │ Usuário │ Novos │ Atual. │ Ignor. │ Erros  │
│ 21/12 14:32   │ XLSX    │ admin   │ 120   │ 45     │ 3      │ 5 [ver]│
├──────────────────────────────────────────────────────────────────────┤
│ Detalhe da carga → tabela de erros por linha, com [Baixar erros CSV]  │
└──────────────────────────────────────────────────────────────────────┘
```

## 6. Documentos `/admin/documentos`

```
┌──────────────────────────────────────────────────────────────────────┐
│ Documentos do assistente                       [Enviar PDF]           │
├──────────────────────────────────────────────────────────────────────┤
│ Nome               │ Páginas │ Status          │ Versão │ Ações       │
│ Lei 14.133/2021    │ 190     │ ● Indexado      │ 1      │ [Reindexar] │
│ Manual de dispensa │ 24      │ ◌ Indexando…    │ 2      │ [Remover]   │
│ Scan antigo.pdf    │ 8       │ ✕ Sem texto     │ 1      │ [Remover]   │
└──────────────────────────────────────────────────────────────────────┘
```

## Princípios de interface

- **Mobile first:** gráficos e tabela se reorganizam em uma coluna; a tabela rola na horizontal.
- **Acessibilidade:** navegação por teclado, foco visível, contraste AA, estado nunca só por cor.
- **Estados vazios, de carga e de erro** em toda tela.
- **Linguagem simples**, pensando no cidadão.
