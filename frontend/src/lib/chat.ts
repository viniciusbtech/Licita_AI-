import { api } from "./api";
import type { Locale } from "./translations";

export type DocumentReference = {
  documento: string;
  pagina: number;
  trecho: string;
  // Só vem preenchido quando o documento puder ser aberto publicamente (hoje nunca).
  url?: string | null;
};
export type ChatResponse = {
  status:
    | "ok"
    | "sem_resultado"
    | "esclarecer"
    | "fora_do_escopo"
    | "bloqueada"
    | "respondida"
    | "sem_evidencia";
  resposta: string;
  tabela: { colunas: string[]; linhas: (string | number | boolean | null)[][] } | null;
  auditoria: {
    sql: string;
    fonte: string;
    consultado_em: string;
    limite_linhas: number;
    truncado: boolean;
    modelo: string;
  } | null;
  referencias?: DocumentReference[];
  auditoria_documental?: {
    consultado_em: string;
    trechos_recuperados: number;
    melhor_distancia: number | null;
    modelo: string | null;
  } | null;
};

export function askAssistant(pergunta: string, signal?: AbortSignal) {
  // O servidor pode repetir a chamada ao modelo quando o provedor está sobrecarregado.
  return api<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify({ pergunta }),
    timeoutMs: 90000,
    signal,
  });
}

export function formatCell(
  column: string,
  value: string | number | boolean | null,
  locale: Locale,
): string {
  if (value === null) return "—";
  if (typeof value === "boolean") return value ? "✓" : "✗";
  if (typeof value === "number") {
    if (column.toLowerCase().includes("valor"))
      return new Intl.NumberFormat(locale, { style: "currency", currency: "BRL" }).format(value);
    // Anos e meses não levam separador de milhar.
    return Number.isInteger(value)
      ? String(value)
      : new Intl.NumberFormat(locale, { maximumFractionDigits: 2 }).format(value);
  }
  const date = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
  if (!date) return value;
  return locale === "pt-BR"
    ? `${date[3]}/${date[2]}/${date[1]}`
    : `${date[2]}/${date[3]}/${date[1]}`;
}
