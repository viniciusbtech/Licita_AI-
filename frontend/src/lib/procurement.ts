import type { Locale, MessageKey } from "./translations";

export type Procedure = "auction" | "directAward" | "nonCompetitive";
export type ProcurementRecord = {
  id: string;
  purchaseType: "goods" | "services" | "unknown";
  procedure: Procedure;
  subject: string;
  unit: string;
  openedAt: string;
  estimatedCents: number | null;
  status: string;
  lastMovement: string;
  stageEnteredAt: string;
  sector: string;
  synthetic?: boolean;
  activeFlag?: boolean;
  alertFlag?: boolean;
  group?: string;
  finalCents?: number | null;
  closedAt?: string;
  publishedAt?: string;
  daysOpen?: number | null;
  daysWithoutMovement?: number | null;
  processingDays?: number | null;
};
export const procedures = ["auction", "directAward", "nonCompetitive"] as const;
export const referenceDate = "2026-12-01";
const dayMs = 86400000;
const activeStages = new Set([
  "ANÁLISE INICIAL CCL",
  "PESQUISA DE PREÇOS",
  "AJUSTES DEMANDANTE",
  "DOTAÇÃO",
  "PGF",
  "EDITAL",
  "PREGOEIRO",
]);
const closedStages = new Set([
  "HOMOLOGADO",
  "CONCLUÍDO",
  "CIÊNCIA DO REQUISITANTE",
  "DESERTO",
  "ARQUIVADO PELO DEMANDANTE",
  "ARQUIVADO PELO REQUISITANTE",
]);

export function daysSince(value: string): number | null {
  if (!value) return null;
  const days = (Date.parse(referenceDate) - Date.parse(value)) / dayMs;
  return Number.isFinite(days) && days >= 0 ? days : null;
}
export function isActive(record: ProcurementRecord) {
  return record.activeFlag ?? activeStages.has(record.status);
}
export function isAlert(record: ProcurementRecord) {
  if (record.alertFlag !== undefined) return record.alertFlag;
  const days = daysSince(record.lastMovement || record.openedAt);
  return isActive(record) && daysSince(record.openedAt) !== null && days !== null && days > 15;
}
export function statusKey(record: ProcurementRecord): MessageKey {
  if (isAlert(record)) return "alert";
  if (isActive(record)) return "active";
  return (record.group ? record.group !== "DESCONHECIDO" : closedStages.has(record.status))
    ? "closed"
    : "unknown";
}
const subjects: Record<string, string> = {
  "Materiais de laboratório": "Laboratory supplies",
  "Apoio técnico": "Technical support",
  Mobiliário: "Furniture",
  Capacitação: "Training",
  Computadores: "Computers",
  "Material de escritório": "Office supplies",
  "Licenciamento de software": "Software licensing",
  "Manutenção de equipamentos": "Equipment maintenance",
};
const stages: Record<string, string> = {
  "ANÁLISE INICIAL CCL": "Initial procurement review",
  "PESQUISA DE PREÇOS": "Market price research",
  "AJUSTES DEMANDANTE": "Requester adjustments",
  DOTAÇÃO: "Budget allocation",
  PGF: "Legal review",
  EDITAL: "Tender notice",
  PREGOEIRO: "Bidding officer",
  HOMOLOGADO: "Award ratified",
  CONCLUÍDO: "Completed",
  "CIÊNCIA DO REQUISITANTE": "Requester acknowledgement",
  DESERTO: "No bids received",
  "ARQUIVADO PELO DEMANDANTE": "Archived by requester",
  "ARQUIVADO PELO REQUISITANTE": "Archived by requester",
};
export function subjectLabel(record: ProcurementRecord, locale: Locale) {
  if (record.synthetic === false) return record.subject;
  const subject = record.subject.replace(/ - fictício$/, "");
  return locale === "en" ? (subjects[subject] ?? subject) : subject;
}
export function unitLabel(unit: string, locale: Locale) {
  return locale === "en" ? unit.replace(/^UNIDADE /, "UNIT ") : unit;
}
export function stageNameLabel(stage: string, locale: Locale) {
  return locale === "en" ? (stages[stage] ?? stage) : stage;
}
export function stageLabel(record: ProcurementRecord, locale: Locale) {
  return stageNameLabel(record.status, locale);
}
export type Filters = {
  procedure: string;
  status: string;
  unit: string;
  month: string;
  from: string;
  to: string;
  purchaseType: string;
  search: string;
};
export const emptyFilters: Filters = {
  procedure: "",
  status: "",
  unit: "",
  month: "",
  from: "",
  to: "",
  purchaseType: "",
  search: "",
};
export function filterRecords(records: ProcurementRecord[], filters: Filters, locale: Locale) {
  const query = filters.search.trim().toLocaleLowerCase(locale);
  return records.filter((record) => {
    const statusMatches =
      !filters.status ||
      (filters.status.startsWith("stage:")
        ? record.status === filters.status.slice(6)
        : filters.status === "active"
          ? isActive(record)
          : statusKey(record) === filters.status);
    const text = [
      record.id,
      record.subject,
      subjectLabel(record, locale),
      record.unit,
      unitLabel(record.unit, locale),
    ]
      .join(" ")
      .toLocaleLowerCase(locale);
    return (
      (!filters.procedure || record.procedure === filters.procedure) &&
      statusMatches &&
      (!filters.unit || record.unit === filters.unit) &&
      (!filters.month || record.openedAt.slice(0, 7) === filters.month) &&
      (!filters.from || record.openedAt >= filters.from) &&
      (!filters.to || record.openedAt <= filters.to) &&
      (!filters.purchaseType || record.purchaseType === filters.purchaseType) &&
      (!query || text.includes(query))
    );
  });
}
export function getIndicators(records: ProcurementRecord[]) {
  const active = records.filter(isActive);
  const validDays = active
    .map((record) => daysSince(record.openedAt))
    .filter((days): days is number => days !== null);
  const validValues = records.filter(
    (record) => record.estimatedCents !== null && record.estimatedCents > 0,
  );
  const cents = validValues.reduce((sum, record) => sum + (record.estimatedCents ?? 0), 0);
  return {
    alertThreshold: 15,
    active: active.length,
    cents,
    missingValues: records.length - validValues.length,
    averageDays: validDays.length
      ? Math.round(validDays.reduce((sum, days) => sum + days, 0) / validDays.length)
      : null,
    missingDays: active.length - validDays.length,
    alerts: records.filter(isAlert).length,
    missingAlerts: active.filter(
      (record) =>
        daysSince(record.openedAt) === null ||
        daysSince(record.lastMovement || record.openedAt) === null,
    ).length,
    alertsFromOpening: records.filter((record) => isAlert(record) && !record.lastMovement).length,
  };
}

export type ProcurementSort = "default" | "asc" | "desc" | "numberAsc" | "numberDesc";
export type IndicatorSummary = ReturnType<typeof getIndicators>;
export type ChartData = {
  procedure: { key: string; count: number }[];
  types: { key: string; count: number }[];
  stages: { key: string; count: number }[];
  months: { key: string; count: number }[];
  bottlenecks: {
    key: string;
    stage: string;
    sector: string;
    count: number;
    days: number | null;
    alerts: number;
  }[];
};
