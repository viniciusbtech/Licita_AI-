# Licita_AI — Indicadores e regras de negócio (T004–T005)

> **Status: rascunho dependente da tabela real.** A definição dos indicadores segue os campos que a tabela de origem fornece. Os nomes de colunas e os valores de situação abaixo são **hipóteses** até recebermos o cabeçalho e os valores distintos da planilha real. Quando chegarem, a seção "Mapeamento" é atualizada e o resto permanece.

## 1. Princípio

Os indicadores são calculados **a partir do que a tabela informa**, sem inferir prazos legais nem preencher datas ausentes. Quando falta dado, o indicador diz que não pode ser calculado, em vez de chutar um valor.

## 2. Classificação de situação (T004)

Cada processo tem uma **situação** (texto vindo da tabela), que o ETL normaliza e classifica em um **grupo**. A classificação fica numa tabela de configuração (`situacao_grupo`), não no código.

| Grupo | Significado | Entra em "ativos"? | Exemplos de situação (hipótese) |
| --- | --- | --- | --- |
| `EM_ANDAMENTO` | Processo em tramitação | **Sim** | Em análise, Aguardando parecer, Em licitação, Publicado |
| `HOMOLOGADO` | Resultado homologado | Não | Homologado, Adjudicado |
| `CONCLUIDO` | Encerrado com contratação/entrega | Não | Concluído, Contratado, Empenhado |
| `DESERTO` | Sem licitantes/propostas válidas | Não | Deserto, Fracassado |
| `ARQUIVADO` | Encerrado sem contratar | Não | Arquivado, Cancelado, Revogado, Anulado |
| `DESCONHECIDO` | Situação não mapeada | **Não** (e é sinalizado) | Qualquer texto fora da tabela |

Uma situação nova **nunca** é descartada: vai para `DESCONHECIDO` e aparece no relatório de erros/avisos da importação.

## 3. Indicadores (T004)

| Indicador | Definição | Observações |
| --- | --- | --- |
| **Processos ativos** | Quantidade com grupo `EM_ANDAMENTO`. | |
| **Homologados** | Quantidade com grupo `HOMOLOGADO`. | |
| **Concluídos** | Quantidade com grupo `CONCLUIDO`. | |
| **Desertos / Arquivados** | Quantidades por grupo, mostradas à parte. | Não somam em "ativos" |
| **Valor total estimado** | Soma de `valor_estimado` dos processos filtrados. | Valores nulos ficam fora da soma e são contados em "sem valor informado". Decimal exato, nunca float. |
| **Valor homologado** | Soma do valor dos processos `HOMOLOGADO`. Se a tabela trouxer valor homologado/adjudicado, usa esse; senão usa o estimado e **rotula como estimado**. | Depende da tabela |
| **Tempo de tramitação (concluídos)** | `data_conclusao − data_abertura`, em dias corridos, só para processos finalizados com as duas datas válidas. Mostra média e mediana. | |
| **Tempo em aberto (ativos)** | `hoje − data_abertura`, em dias corridos, só para ativos com data de abertura. Mostra média e mediana. | "Hoje" em `America/Sao_Paulo` |
| **Volume por modalidade / situação / tipo** | Contagens agrupadas por Pregão, Dispensa, Inexigibilidade; por situação; por BENS/SERVIÇOS. | |
| **Evolução mensal** | Processos abertos por mês, usando `data_abertura`. | |

Todos os indicadores respeitam os **filtros ativos** (período, modalidade, situação, unidade, texto). Cada cartão mostra quantos processos ficaram **de fora do cálculo** por falta de dado.

## 4. Atraso e alerta (T005)

### 4.1 Regra: não presumir prazo legal

O sistema **não** aplica prazos da Lei 14.133/2021 nem de normas internas, porque cada processo tem prazos próprios e não temos o dado. A palavra **"atraso"** fica reservada para quando houver uma data-limite na tabela. O que o sistema calcula por padrão é **alerta de inatividade**.

### 4.2 Alerta de inatividade (padrão)

Um processo está **em alerta** quando:

- está em `EM_ANDAMENTO`; **e**
- a data de referência de movimentação existe; **e**
- `hoje − data_referência > limite_dias`.

Em que:
- `data_referência` = `data_ultima_movimentacao` se a tabela tiver; senão `data_abertura` (e o alerta é rotulado "**tempo desde a abertura**", não "parado").
- `limite_dias` é **configurável**, com padrão **15 dias** (o exemplo "paradas há mais de 15 dias" do escopo). Fica em configuração, e a interface mostra o valor usado.
- Pode haver limites diferentes por modalidade (opcional).

### 4.3 Atraso (somente se houver prazo na tabela)

Se a tabela tiver `data_limite` / `prazo`, um processo `EM_ANDAMENTO` com `hoje > data_limite` é **atrasado**. Sem essa coluna, o indicador **não é exibido**.

### 4.4 Casos especiais

| Caso | Tratamento |
| --- | --- |
| **Arquivado** | Fora de "ativos", de alerta e de atraso. Conta em volume e valor, em linha própria. |
| **Deserto** | Fora de "ativos" e de alerta. Contado à parte. Não entra no tempo de tramitação, a menos que a tabela dê data de encerramento. |
| **Sem data de abertura** | Entra em contagens e valores. **Fica fora** de tempo médio, evolução mensal e alerta. Contado como "sem data". |
| **Sem data de movimentação** | O alerta usa a abertura e é rotulado como tal. |
| **Data futura ou impossível** | Rejeitada no ETL (linha com erro) ou marcada como inválida; não entra em cálculos de tempo. |
| **Data de conclusão anterior à abertura** | Linha sinalizada com erro de consistência; fora do tempo de tramitação. |
| **Valor nulo ou zero** | Fora da soma e da média de valor; contado em "sem valor". Zero legítimo (ex.: sem custo) é aceito só se a tabela deixar claro. |
| **Situação desconhecida** | Grupo `DESCONHECIDO`, fora de "ativos", com aviso na importação. |

### 4.5 Limitação conhecida

Sem o **histórico de transições de status** não é possível medir permanência por etapa. O gráfico de gargalos mostra a **distribuição atual por situação**, e o tempo por etapa fica para o pós-MVP.

## 5. Mapeamento com a tabela mockada (`data/mock/*.csv`)

Separador `;`, UTF-8. 300 processos sintéticos (100 por modalidade). Coluna `natureza_dados` = `SINTÉTICO`.

### 5.1 Colunas

| Coluna | Tipo | Obrigatória | Observação |
| --- | --- | --- | --- |
| `modalidade` | texto → enum | sim | Pregão, Dispensa, Inexigibilidade |
| `numero_processo` | texto | sim | Único (chave); formato `MOCK-PE-0001/2026` |
| `objeto` | texto | sim | |
| `demandante` | texto | sim | |
| `data_abertura` | data | sim | |
| `data_publicacao` | data | não | Vazia em 256 de 300 |
| `valor_estimado` | decimal | sim | |
| `valor_final` | decimal | não | Só em processos homologados/concluídos |
| `tipo` | enum | sim | BENS, SERVIÇOS |
| `situacao` | texto → grupo | sim | 13 valores (ver 5.2) |
| `setor_atual` | texto | sim | DEMANDANTE, CCL, ORÇAMENTO, PGF, ENCERRADO |
| `data_entrada_etapa` | data | sim | Entrada na situação atual |
| `data_ultima_movimentacao` | data | sim | Base do alerta |
| `data_encerramento` | data | não | Vazia nos ativos |
| `natureza_dados` | texto | sim | SINTÉTICO |

**Não existe coluna de data-limite → "atraso" não é calculado** (ADR-007).

### 5.2 Situação → grupo

| Situação | Grupo | Ativo? |
| --- | --- | --- |
| ANÁLISE INICIAL CCL, PESQUISA DE PREÇOS, AJUSTES DEMANDANTE, DOTAÇÃO, PGF, EDITAL, PREGOEIRO | `EM_ANDAMENTO` | Sim |
| HOMOLOGADO | `HOMOLOGADO` | Não |
| CONCLUÍDO, **CIÊNCIA DO REQUISITANTE** | `CONCLUIDO` | Não |
| DESERTO | `DESERTO` | Não |
| ARQUIVADO PELO DEMANDANTE, ARQUIVADO PELO REQUISITANTE | `ARQUIVADO` | Não |

Resultado nos dados: 208 ativos e 92 encerrados.

### 5.3 Data-base
`DATA_BASE` é configuração. Nos dados de demonstração e nos testes vale **2026-12-01**, e o sistema usa essa data no lugar de "hoje". Em produção, com dados reais, usa a data atual (`America/Sao_Paulo`).

### 5.4 Forma de contratação
Dispensa e Inexigibilidade são **contratação direta**, não modalidades de licitação. Mantemos a coluna `modalidade` por conveniência operacional e derivamos `forma_contratacao`:

| modalidade | forma_contratacao |
| --- | --- |
| Pregão | Licitação |
| Dispensa | Contratação direta |
| Inexigibilidade | Contratação direta |

Na interface e nas respostas da IA usamos "tipo de procedimento" para os três.
