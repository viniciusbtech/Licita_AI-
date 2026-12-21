import type { Locale, MessageKey } from "./translations";

export type Procedure = "auction" | "directAward" | "nonCompetitive";
export type ProcurementRecord = {
  id: string; procedure: Procedure; subject: string; unit: string;
  openedAt: string; estimatedCents: number | null; status: string; lastMovement: string;
};
export const procedures = ["auction", "directAward", "nonCompetitive"] as const;
export const referenceDate = "2026-12-01";
const dayMs = 86400000;
const activeStages = new Set(["ANÁLISE INICIAL CCL", "PESQUISA DE PREÇOS", "AJUSTES DEMANDANTE", "DOTAÇÃO", "PGF", "EDITAL", "PREGOEIRO"]);
const closedStages = new Set(["HOMOLOGADO", "CONCLUÍDO", "CIÊNCIA DO REQUISITANTE", "DESERTO", "ARQUIVADO PELO DEMANDANTE", "ARQUIVADO PELO REQUISITANTE"]);

export function daysSince(value: string): number | null {
  if (!value) return null;
  const days = (Date.parse(referenceDate) - Date.parse(value)) / dayMs;
  return Number.isFinite(days) && days >= 0 ? days : null;
}
export function isActive(record: ProcurementRecord) {
  return activeStages.has(record.status);
}
export function isAlert(record: ProcurementRecord) {
  const days = daysSince(record.lastMovement);
  return isActive(record) && daysSince(record.openedAt) !== null && days !== null && days > 15;
}
export function statusKey(record: ProcurementRecord): MessageKey {
  if (isAlert(record)) return "alert";
  if (isActive(record)) return "active";
  return closedStages.has(record.status) ? "closed" : "unknown";
}
const subjects: Record<string, string> = {
  "Materiais de laboratório": "Laboratory supplies", "Apoio técnico": "Technical support",
  "Mobiliário": "Furniture", "Capacitação": "Training", "Computadores": "Computers",
  "Material de escritório": "Office supplies", "Licenciamento de software": "Software licensing",
  "Manutenção de equipamentos": "Equipment maintenance",
};
const stages: Record<string, string> = {
  "ANÁLISE INICIAL CCL": "Initial procurement review", "PESQUISA DE PREÇOS": "Market price research",
  "AJUSTES DEMANDANTE": "Requester adjustments", "DOTAÇÃO": "Budget allocation", "PGF": "Legal review",
  "EDITAL": "Tender notice", "PREGOEIRO": "Bidding officer", "HOMOLOGADO": "Award ratified",
  "CONCLUÍDO": "Completed", "CIÊNCIA DO REQUISITANTE": "Requester acknowledgement", "DESERTO": "No bids received",
  "ARQUIVADO PELO DEMANDANTE": "Archived by requester", "ARQUIVADO PELO REQUISITANTE": "Archived by requester",
};
export function subjectLabel(record: ProcurementRecord, locale: Locale) {
  const subject = record.subject.replace(/ - fictício$/, "");
  return locale === "en" ? subjects[subject] ?? subject : subject;
}
export function unitLabel(unit: string, locale: Locale) {
  return locale === "en" ? unit.replace(/^UNIDADE /, "UNIT ") : unit;
}
export function stageLabel(record: ProcurementRecord, locale: Locale) {
  return locale === "en" ? stages[record.status] ?? record.status : record.status;
}
export type Filters = { procedure: string; status: string; unit: string; month: string; search: string };
export const emptyFilters: Filters = { procedure: "", status: "", unit: "", month: "", search: "" };
export function filterRecords(records: ProcurementRecord[], filters: Filters, locale: Locale) {
  const query = filters.search.trim().toLocaleLowerCase(locale);
  return records.filter(record => {
    const statusMatches = !filters.status || (filters.status === "active" ? isActive(record) : statusKey(record) === filters.status);
    const text = [record.id, record.subject, subjectLabel(record, locale), record.unit, unitLabel(record.unit, locale)].join(" ").toLocaleLowerCase(locale);
    return (!filters.procedure || record.procedure === filters.procedure) && statusMatches &&
      (!filters.unit || record.unit === filters.unit) && (!filters.month || record.openedAt.slice(0, 7) === filters.month) &&
      (!query || text.includes(query));
  });
}
export function getIndicators(records: ProcurementRecord[]) {
  const active = records.filter(isActive);
  const validDays = active.map(record => daysSince(record.openedAt)).filter((days): days is number => days !== null);
  const validValues = records.filter(record => record.estimatedCents !== null && record.estimatedCents > 0);
  const cents = validValues.reduce((sum, record) => sum + (record.estimatedCents ?? 0), 0);
  return {
    active: active.length, cents, missingValues: records.length - validValues.length,
    averageDays: validDays.length ? Math.round(validDays.reduce((sum, days) => sum + days, 0) / validDays.length) : null,
    missingDays: active.length - validDays.length, alerts: records.filter(isAlert).length,
  };
}
