import { api, apiBlob } from "./api";
import { downloadBlob } from "./download";
import {
  type Filters,
  type ProcurementRecord,
  type Procedure,
  type ProcurementSort,
  type IndicatorSummary,
  type ChartData,
} from "./procurement";

type ProcessRow = {
  numero_processo: string;
  modalidade: string;
  objeto: string;
  demandante: string;
  tipo: string;
  valor_estimado: number | null;
  valor_final: number | null;
  situacao: string;
  grupo_situacao: string;
  ativo: boolean;
  setor_atual: string;
  data_abertura: string;
  data_publicacao: string | null;
  data_entrada_etapa: string | null;
  data_ultima_movimentacao: string | null;
  data_encerramento: string | null;
  dias_em_aberto: number | null;
  dias_sem_movimentacao: number | null;
  em_alerta: boolean;
  dias_tramitacao: number | null;
  natureza_dados: string;
};
type ProcessPage = { total: number; pagina: number; tamanho: number; itens: ProcessRow[] };
export type FilterOptions = {
  modalidades: string[];
  situacoes: { situacao: string; grupo: string }[];
  grupos: string[];
  tipos: string[];
  demandantes: string[];
  setores: string[];
  periodo: { inicio: string | null; fim: string | null };
  total_geral: number;
  ultima_atualizacao: string | null;
  data_referencia: string;
  alerta_dias: number;
};
type KPIs = {
  total_processos: number;
  ativos: number;
  valor_total_estimado: number;
  tempo_medio_em_aberto_dias: number | null;
  em_alerta: number;
  alerta_dias: number;
  data_referencia: string;
  sem_valor_estimado: number;
  ativos_sem_movimentacao: number;
};
type Distribution = { itens: { chave: string; quantidade: number; valor_estimado: number }[] };
type Monthly = { itens: { mes: string; quantidade: number; valor_estimado: number }[] };
type Stages = {
  itens: {
    situacao: string;
    setor_atual: string;
    quantidade: number;
    dias_medios_na_etapa: number | null;
    dias_maximo_na_etapa: number | null;
    em_alerta: number;
  }[];
};
export const procedureNames: Record<Procedure, string> = {
  auction: "Pregão",
  directAward: "Dispensa",
  nonCompetitive: "Inexigibilidade",
};
export function procedureKey(name: string): Procedure | null {
  return (
    (Object.keys(procedureNames) as Procedure[]).find((key) => procedureNames[key] === name) ?? null
  );
}
export function purchaseTypeKey(name: string): ProcurementRecord["purchaseType"] {
  return name === "BENS" ? "goods" : name === "SERVIÇOS" ? "services" : "unknown";
}
export function mapRecord(row: ProcessRow): ProcurementRecord {
  const procedure = procedureKey(row.modalidade);
  if (!procedure) throw new Error("Tipo de procedimento desconhecido.");
  return {
    id: row.numero_processo,
    procedure,
    purchaseType: purchaseTypeKey(row.tipo),
    subject: row.objeto,
    unit: row.demandante,
    openedAt: row.data_abertura,
    estimatedCents:
      row.valor_estimado === null ? null : Math.round(Number(row.valor_estimado) * 100),
    status: row.situacao,
    lastMovement: row.data_ultima_movimentacao ?? "",
    stageEnteredAt: row.data_entrada_etapa ?? "",
    sector: row.setor_atual,
    activeFlag: row.ativo,
    alertFlag: row.em_alerta,
    group: row.grupo_situacao,
    synthetic: row.natureza_dados === "SINTÉTICO",
    finalCents: row.valor_final === null ? null : Math.round(Number(row.valor_final) * 100),
    closedAt: row.data_encerramento ?? "",
    publishedAt: row.data_publicacao ?? "",
    daysOpen: row.dias_em_aberto,
    daysWithoutMovement: row.dias_sem_movimentacao,
    processingDays: row.dias_tramitacao,
  };
}
export function buildApiFilters(filters: Filters): URLSearchParams {
  const params = new URLSearchParams();
  if (filters.procedure in procedureNames && filters.procedure)
    params.set("modalidade", procedureNames[filters.procedure as Procedure]);
  if (filters.status === "active") params.set("ativo", "true");
  else if (filters.status === "alert") params.set("em_alerta", "true");
  else if (filters.status === "closed")
    for (const group of ["HOMOLOGADO", "CONCLUIDO", "DESERTO", "ARQUIVADO"])
      params.append("grupo", group);
  else if (filters.status === "unknown") params.set("grupo", "DESCONHECIDO");
  else if (filters.status.startsWith("stage:")) params.set("situacao", filters.status.slice(6));
  if (filters.unit) params.set("demandante", filters.unit);
  if (filters.purchaseType === "goods") params.set("tipo", "BENS");
  if (filters.purchaseType === "services") params.set("tipo", "SERVIÇOS");
  if (filters.search.trim()) params.set("busca", filters.search.trim().slice(0, 100));
  if (/^\d{4}-(0[1-9]|1[0-2])$/.test(filters.month)) {
    const [year, month] = filters.month.split("-").map(Number);
    const lastDay = new Date(Date.UTC(year, month, 0)).getUTCDate();
    params.set("data_inicio", filters.month + "-01");
    params.set("data_fim", filters.month + "-" + lastDay);
  } else {
    if (filters.from) params.set("data_inicio", filters.from);
    if (filters.to) params.set("data_fim", filters.to);
  }
  return params;
}
function orderedQuery(query: string, sort: ProcurementSort) {
  const params = new URLSearchParams(query);
  params.set(
    "ordenar_por",
    sort === "numberAsc" || sort === "numberDesc"
      ? "numero_processo"
      : sort === "asc" || sort === "desc"
        ? "valor_estimado"
        : "data_abertura",
  );
  params.set("ordem", sort === "asc" || sort === "numberAsc" ? "asc" : "desc");
  return params;
}
export async function fetchOptions(signal?: AbortSignal) {
  return api<FilterOptions>("/filtros", { signal });
}
export async function fetchRecords(
  query: string,
  page: number,
  size: number,
  sort: ProcurementSort,
  signal?: AbortSignal,
) {
  const params = orderedQuery(query, sort);
  params.set("pagina", String(page));
  params.set("tamanho", String(size));
  const response = await api<ProcessPage>("/processos?" + params, { signal });
  return { records: response.itens.map(mapRecord), total: response.total, page: response.pagina };
}
export async function fetchOverview(query: string, signal?: AbortSignal) {
  const params = "&" + query;
  const [kpis, procedure, type, stage, monthly, bottlenecks] = await Promise.all([
    api<KPIs>("/kpis?" + query, { signal }),
    api<Distribution>("/graficos/distribuicao?por=modalidade" + params, { signal }),
    api<Distribution>("/graficos/distribuicao?por=tipo" + params, { signal }),
    api<Distribution>("/graficos/distribuicao?por=situacao" + params, { signal }),
    api<Monthly>("/graficos/evolucao-mensal?" + query, { signal }),
    api<Stages>("/graficos/etapas?" + query, { signal }),
  ]);
  const summary: IndicatorSummary = {
    active: kpis.ativos,
    cents: Math.round(Number(kpis.valor_total_estimado) * 100),
    missingValues: kpis.sem_valor_estimado,
    averageDays: kpis.tempo_medio_em_aberto_dias,
    missingDays: 0,
    alerts: kpis.em_alerta,
    missingAlerts: kpis.ativos_sem_movimentacao,
    alertsFromOpening: 0,
    alertThreshold: kpis.alerta_dias,
  };
  const charts: ChartData = {
    procedure: procedure.itens.map((item) => ({
      key: procedureKey(item.chave) ?? item.chave,
      count: item.quantidade,
    })),
    types: type.itens.map((item) => ({ key: purchaseTypeKey(item.chave), count: item.quantidade })),
    stages: stage.itens.map((item) => ({ key: item.chave, count: item.quantidade })),
    months: monthly.itens.map((item) => ({ key: item.mes, count: item.quantidade })),
    bottlenecks: bottlenecks.itens.map((item) => ({
      key: item.situacao + " · " + item.setor_atual,
      stage: item.situacao,
      sector: item.setor_atual,
      count: item.quantidade,
      days: item.dias_medios_na_etapa,
      alerts: item.em_alerta,
    })),
  };
  return { summary, charts, reference: kpis.data_referencia, total: kpis.total_processos };
}
export async function exportLiveCsv(query: string, sort: ProcurementSort) {
  downloadBlob(
    await apiBlob("/processos/exportar.csv?" + orderedQuery(query, sort), { timeoutMs: 120000 }),
    "processos.csv",
  );
}
export async function fetchAllRecords(query: string, sort: ProcurementSort) {
  const first = await fetchRecords(query, 1, 100, sort);
  const records = [...first.records];
  for (let page = 2; page <= Math.ceil(first.total / 100); page += 1) {
    records.push(...(await fetchRecords(query, page, 100, sort)).records);
  }
  return records;
}
