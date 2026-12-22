import { messages, type MessageKey } from "./translations";

// Só por pedido explícito: por padrão o front usa a API real, inclusive com `npm run dev`.
export const demoMode =
  process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_DEMO_MODE === "true";
const base = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
export class ApiError extends Error {
  constructor(
    public status: number,
    public messageKey: MessageKey,
    public payload?: unknown,
  ) {
    super(messages["pt-BR"][messageKey]);
    this.name = "ApiError";
  }
}
function message(status: number): MessageKey {
  if (status === 401) return "sessionExpired";
  if (status === 403) return "forbidden";
  if (status === 413) return "fileTooLarge";
  if (status === 415) return "invalidFile";
  if (status === 429) return "rateLimit";
  if (status === 0 || status >= 500) return "unavailable";
  if (status === 404) return "resourceNotFound";
  return "requestFailed";
}
// Hospedagem gratuita adormece a API, que leva cerca de 1 minuto para responder de novo.
const DEFAULT_TIMEOUT_MS = 75000;
type ApiOptions = RequestInit & { token?: string; timeoutMs?: number };
async function request(path: string, options: ApiOptions, accept: string) {
  const { token, timeoutMs = DEFAULT_TIMEOUT_MS, ...init } = options;
  const headers = new Headers(init.headers);
  headers.set("Accept", accept);
  if (typeof document !== "undefined")
    headers.set("Accept-Language", document.documentElement.lang);
  if (typeof init.body === "string" && !headers.has("Content-Type"))
    headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(base + path, {
      ...init,
      headers,
      cache: "no-store",
      signal: AbortSignal.any([
        AbortSignal.timeout(timeoutMs),
        ...(init.signal ? [init.signal] : []),
      ]),
    });
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError(0, message(0));
  }
  if (!response.ok) {
    if (response.status === 401 && token && typeof window !== "undefined")
      window.dispatchEvent(new CustomEvent("licita:expired", { detail: token }));
    const payload: unknown = await response.json().catch(() => undefined);
    throw new ApiError(response.status, message(response.status), payload);
  }
  return response;
}
export async function api<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const response = await request(path, options, "application/json");
  if (response.status === 204) return undefined as T;
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(502, "invalidResponse");
  }
}
export async function apiBlob(path: string, options: ApiOptions = {}): Promise<Blob> {
  return (await request(path, options, "text/csv, application/octet-stream")).blob();
}
