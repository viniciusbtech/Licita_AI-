import { emptyFilters, type Filters } from "./procurement";
import type { Locale } from "./translations";
const filterKeys = Object.keys(emptyFilters) as (keyof Filters)[];
export function readFilters(params: Pick<URLSearchParams, "get">): Filters {
  const filters = Object.fromEntries(
    filterKeys.map((key) => [key, params.get(key) ?? ""]),
  ) as Filters;
  filters.search = filters.search.slice(0, 100);
  return filters;
}
export function writeFilters(next: Filters) {
  const url = new URL(window.location.href);
  for (const key of filterKeys) {
    if (next[key]) url.searchParams.set(key, next[key]);
    else url.searchParams.delete(key);
  }
  window.history.replaceState(null, "", url);
}
export function formatPeriod(filters: Filters, locale: Locale, allPeriod: string) {
  if (/^\d{4}-(0[1-9]|1[0-2])$/.test(filters.month))
    return new Intl.DateTimeFormat(locale, {
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    }).format(new Date(filters.month + "-01T00:00:00Z"));
  return filters.from || filters.to ? `${filters.from || "…"} – ${filters.to || "…"}` : allPeriod;
}
export function monthRange(start?: string | null, end?: string | null) {
  if (!start || !end) return [];
  const current = new Date(start.slice(0, 7) + "-01T00:00:00Z");
  const last = new Date(end.slice(0, 7) + "-01T00:00:00Z");
  const months: string[] = [];
  while (current <= last && months.length < 1200) {
    months.push(current.toISOString().slice(0, 7));
    current.setUTCMonth(current.getUTCMonth() + 1);
  }
  return months;
}
