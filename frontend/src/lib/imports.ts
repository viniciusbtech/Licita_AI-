import { api, apiBlob, ApiError, demoMode } from "./api";
import { downloadBlob, downloadCsv } from "./download";
import type { MessageKey, Locale } from "./translations";
import { messages } from "./translations";

export type Counts = {
  linhas_lidas: number;
  inseridos: number;
  atualizados: number;
  ignorados: number;
  com_erro: number;
};
export type ImportBatch = Counts & {
  id: number;
  origem: string;
  arquivo: string;
  status: string;
  iniciado_em: string;
  finalizado_em: string | null;
};
export type ImportIssue = {
  linha: number;
  campo: string;
  mensagem: string;
  valor_bruto: string | null;
  messageKey?: MessageKey;
};
export type ImportResult = Counts & {
  lote_id?: number;
  abas?: Array<Partial<Counts> & { gid: string; status: string; lote_id?: number; erro?: string }>;
};
export type Page<T> = { total: number; pagina: number; tamanho: number; itens: T[] };
const base = "/admin/importacoes";
const maxSize = 10 * 1024 * 1024;
const historyKey = "licita:demo-imports";
type LocalBatch = ImportBatch & { errors: ImportIssue[]; ids: string[] };
function readHistory(): LocalBatch[] {
  try {
    return JSON.parse(sessionStorage.getItem(historyKey) ?? "[]") as LocalBatch[];
  } catch {
    return [];
  }
}
function saveHistory(batch: LocalBatch) {
  sessionStorage.setItem(historyKey, JSON.stringify([batch, ...readHistory()]));
}
function pageOf<T>(items: T[], page: number, size: number): Page<T> {
  return {
    total: items.length,
    pagina: page,
    tamanho: size,
    itens: items.slice((page - 1) * size, page * size),
  };
}
const fields = [
  "modalidade",
  "numero_processo",
  "objeto",
  "demandante",
  "tipo",
  "data_abertura",
  "situacao",
  "setor_atual",
];
function normalize(value: unknown) {
  return String(value ?? "")
    .trim()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[\s-]+/g, "_");
}
function valueText(value: unknown) {
  return value instanceof Date ? value.toISOString().slice(0, 10) : String(value ?? "").trim();
}
export function validateFile(file: File): MessageKey | null {
  if (!/\.(csv|xlsx)$/i.test(file.name)) return "invalidFile";
  if (file.size > maxSize) return "fileTooLarge";
  if (file.size === 0) return "emptyFile";
  return null;
}
function makeBatch(
  name: string,
  origin: string,
  counts: Counts,
  errors: ImportIssue[],
  ids: string[],
  status = "CONCLUIDO",
): LocalBatch {
  const history = readHistory();
  const now = new Date().toISOString();
  return {
    id: (history[0]?.id ?? 0) + 1,
    arquivo: name,
    origem: origin,
    status,
    iniciado_em: now,
    finalizado_em: now,
    ...counts,
    errors,
    ids,
  };
}
async function demoUpload(file: File, knownIds: string[]): Promise<ImportResult> {
  let rows: unknown[][];
  if (file.name.toLowerCase().endsWith(".xlsx")) {
    const { readSheet } = await import("read-excel-file/browser");
    rows = await readSheet(file);
  } else {
    const { default: Papa } = await import("papaparse");
    const parsed = Papa.parse<string[]>(await file.text(), { skipEmptyLines: "greedy" });
    if (parsed.errors.some((error) => error.type === "Quotes"))
      throw new ApiError(422, "invalidFormat");
    rows = parsed.data;
  }
  const [header, ...data] = rows;
  const normalized = (header ?? []).map(normalize);
  const errors: ImportIssue[] = [];
  const missing = fields.filter((field) => !normalized.includes(field));
  const counts: Counts = {
    linhas_lidas: data.length,
    inseridos: 0,
    atualizados: 0,
    ignorados: 0,
    com_erro: 0,
  };
  const seen = new Set([...knownIds, ...readHistory().flatMap((batch) => batch.ids)]);
  const ids: string[] = [];
  if (!data.length || missing.length) {
    missing.forEach((field) =>
      errors.push({
        linha: 1,
        campo: field,
        mensagem: "Coluna obrigatória ausente",
        valor_bruto: null,
        messageKey: "invalidColumn",
      }),
    );
    if (!data.length)
      errors.push({
        linha: 1,
        campo: "",
        mensagem: "Arquivo vazio",
        valor_bruto: null,
        messageKey: "emptyFile",
      });
    const batch = makeBatch(
      file.name,
      file.name.split(".").pop()!.toUpperCase(),
      counts,
      errors,
      ids,
      "FALHOU",
    );
    saveHistory(batch);
    throw new ApiError(422, missing.length ? "invalidColumn" : "emptyFile");
  }
  data.forEach((row, index) => {
    if (row.every((value) => !valueText(value))) return;
    const before = errors.length;
    fields.forEach((field) => {
      if (!valueText(row[normalized.indexOf(field)]))
        errors.push({
          linha: index + 2,
          campo: field,
          mensagem: "Campo obrigatório ausente",
          valor_bruto: "",
          messageKey: "missingRequired",
        });
    });
    const procedure = normalize(row[normalized.indexOf("modalidade")]);
    const type = normalize(row[normalized.indexOf("tipo")]);
    for (const [field, value, allowed] of [
      ["modalidade", procedure, ["pregao", "dispensa", "inexigibilidade"]],
      ["tipo", type, ["bens", "servicos"]],
    ] as const) {
      if (value && !(allowed as readonly string[]).includes(value))
        errors.push({
          linha: index + 2,
          campo: field,
          mensagem: "Valor inválido",
          valor_bruto: value,
          messageKey: "invalidValue",
        });
    }
    if (errors.length > before) {
      counts.com_erro++;
      return;
    }
    const id = valueText(row[normalized.indexOf("numero_processo")]);
    if (seen.has(id)) {
      counts.ignorados++;
      return;
    }
    seen.add(id);
    ids.push(id);
    counts.inseridos++;
  });
  const batch = makeBatch(
    file.name,
    file.name.split(".").pop()!.toUpperCase(),
    counts,
    errors,
    ids,
  );
  saveHistory(batch);
  return { ...counts, lote_id: batch.id };
}
export async function uploadImport(file: File, token: string, knownIds: string[]) {
  const validation = validateFile(file);
  if (validation) throw new ApiError(400, validation);
  if (demoMode) {
    try {
      return await demoUpload(file, knownIds);
    } catch (error) {
      if (error instanceof ApiError) throw error;
      throw new ApiError(422, "invalidFormat");
    }
  }
  const form = new FormData();
  form.set("arquivo", file);
  return api<ImportResult>(base, { method: "POST", body: form, token, timeoutMs: 120000 });
}
export async function synchronize(token: string, knownIds: string[]): Promise<ImportResult> {
  if (demoMode) {
    const counts = {
      linhas_lidas: knownIds.length,
      inseridos: 0,
      atualizados: 0,
      ignorados: knownIds.length,
      com_erro: 0,
    };
    const batch = makeBatch("mock", "GOOGLE_SHEETS", counts, [], []);
    saveHistory(batch);
    return {
      ...counts,
      abas: [{ gid: "mock", status: "CONCLUIDO", lote_id: batch.id, ...counts }],
    };
  }
  return api<ImportResult>(base + "/sincronizar", { method: "POST", token, timeoutMs: 120000 });
}
export async function listImports(
  token: string,
  page: number,
  signal?: AbortSignal,
): Promise<Page<ImportBatch>> {
  if (demoMode) return pageOf(readHistory(), page, 20);
  return api(base + `?pagina=${page}&tamanho=20`, { token, signal });
}
export async function getImportErrors(
  token: string,
  id: number,
  page: number,
  signal?: AbortSignal,
): Promise<Page<ImportIssue>> {
  if (demoMode)
    return pageOf(readHistory().find((batch) => batch.id === id)?.errors ?? [], page, 50);
  return api(base + `/${id}/erros?pagina=${page}&tamanho=50`, { token, signal });
}
export async function exportImportErrors(token: string, id: number, locale: Locale) {
  const filename = `erros_lote_${id}.csv`;
  if (demoMode) {
    const t = messages[locale];
    downloadCsv(
      [t.row, t.field, t.message, t.rawValue],
      (readHistory().find((batch) => batch.id === id)?.errors ?? []).map((issue) => [
        issue.linha,
        issue.campo,
        issue.messageKey ? t[issue.messageKey] : issue.mensagem,
        issue.valor_bruto,
      ]),
      filename,
    );
    return;
  }
  downloadBlob(await apiBlob(base + `/${id}/erros?formato=csv`, { token }), filename);
}
