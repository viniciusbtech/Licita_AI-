import { api, ApiError } from "./api";
import type { MessageKey } from "./translations";

export type DocumentStatus = "INDEXANDO" | "INDEXADO" | "SEM_TEXTO" | "FALHOU";
export type RagDocument = {
  id: number;
  nome: string;
  status: DocumentStatus;
  versao: number;
  paginas: number | null;
  trechos: number;
  tamanho_bytes: number | null;
  mensagem: string | null;
  atualizado_em: string;
};
export type UploadResult = {
  id: number;
  nome: string;
  acao: "criado" | "atualizado" | "reprocessado" | "inalterado";
  status: DocumentStatus;
  versao: number;
};

const base = "/admin/documentos";
export const maxPdfMb = 60;

export function validatePdf(file: File): MessageKey | null {
  if (!/\.pdf$/i.test(file.name)) return "invalidFile";
  if (file.size > maxPdfMb * 1024 * 1024) return "fileTooLarge";
  if (file.size === 0) return "emptyFile";
  return null;
}
export const listDocuments = (token: string, signal?: AbortSignal) =>
  api<RagDocument[]>(base, { token, signal });
export function uploadDocument(file: File, token: string) {
  const form = new FormData();
  form.set("arquivo", file);
  return api<UploadResult>(base, { method: "POST", body: form, token, timeoutMs: 120000 });
}
export const reindexDocument = (id: number, token: string) =>
  api<{ id: number }>(`${base}/${id}/reindexar`, { method: "POST", token });
export const removeDocument = (id: number, token: string) =>
  api<void>(`${base}/${id}`, { method: "DELETE", token });

/** 409 (duplicado ou em indexação) e 422 (PDF inválido) têm mensagem própria nesta tela. */
export function documentErrorKey(error: unknown): MessageKey {
  if (!(error instanceof ApiError)) return "requestFailed";
  if (error.status === 409) return "docConflict";
  if (error.status === 422) return "docInvalidPdf";
  return error.messageKey;
}
export const hasPending = (docs: RagDocument[]) => docs.some((d) => d.status === "INDEXANDO");
