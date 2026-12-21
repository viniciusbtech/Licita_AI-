import { messages, type MessageKey } from "./translations";

export const demoMode =
  process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_DEMO_MODE !== "false";
const base = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    public status: number,
    public messageKey: MessageKey,
  ) {
    super(messages["pt-BR"][messageKey]);
    this.name = "ApiError";
  }
}

function message(status: number): MessageKey {
  if (status === 401) return "sessionExpired";
  if (status === 403) return "forbidden";
  if (status === 429) return "rateLimit";
  if (status === 0 || status >= 500) return "unavailable";
  if (status === 404) return "resourceNotFound";
  return "requestFailed";
}

export async function api<T>(
  path: string,
  options: RequestInit & { token?: string } = {},
): Promise<T> {
  const { token, ...init } = options;
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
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
      signal: AbortSignal.any([AbortSignal.timeout(15000), ...(init.signal ? [init.signal] : [])]),
    });
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError(0, message(0));
  }
  if (!response.ok) {
    if (response.status === 401 && token)
      window.dispatchEvent(new CustomEvent("licita:expired", { detail: token }));
    throw new ApiError(response.status, message(response.status));
  }
  if (response.status === 204) return undefined as T;
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(502, "invalidResponse");
  }
}
