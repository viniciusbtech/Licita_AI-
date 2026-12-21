"use client";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { CalendarDays, Download, FileText, Filter, PanelRightOpen } from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import { ApiError } from "@/lib/api";
import {
  buildApiFilters,
  fetchOptions,
  fetchRecords,
  fetchOverview,
  exportLiveCsv,
  fetchAllRecords,
  type FilterOptions,
} from "@/lib/procurement-api";
import { exportProcurementPdf } from "@/lib/procurement-export";
import { readFilters, writeFilters, formatPeriod } from "@/lib/procurement-query";
import { type Filters, type ProcurementSort } from "@/lib/procurement";
import { ProcurementIndicators, ProcurementCharts } from "./procurement-charts";
import { FilterBar } from "./procurement-filters";
import { ProcurementTable } from "./procurement-table";
import { ProcurementAssistant } from "./procurement-assistant";
import { Button, StatePanel } from "./ui";

type View = "dashboard" | "processes" | "assistant";
type Results = {
  list: Awaited<ReturnType<typeof fetchRecords>>;
  overview: Awaited<ReturnType<typeof fetchOverview>> | null;
};
type ResultState = { key: string; data: Results | null; error: boolean };

export function LiveProcurementWorkspace({ view }: { view: View }) {
  const { t, locale } = useLanguage();
  const params = useSearchParams();
  const filters = readFilters(params);
  const query = buildApiFilters(filters).toString();
  const [options, setOptions] = useState<FilterOptions | null>(null);
  const [optionsError, setOptionsError] = useState(false);
  const [state, setState] = useState<ResultState | null>(null);
  const [retry, setRetry] = useState(0);
  const [pagination, setPagination] = useState<{
    query: string;
    page: number;
    sort: ProcurementSort;
  }>({ query, page: 0, sort: "default" });
  const page = pagination.query === query ? pagination.page : 0;
  const sort = pagination.sort;
  const size = view === "dashboard" ? 5 : 15;
  const requestKey = JSON.stringify([query, page, sort, size, retry, view]);
  const [assistantOpen, setAssistantOpen] = useState(true);
  const [exporting, setExporting] = useState<"csv" | "pdf" | null>(null);
  const [exportError, setExportError] = useState(false);

  useEffect(() => {
    if (view === "assistant") return;
    const controller = new AbortController();
    fetchOptions(controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) {
          setOptions(value);
          setOptionsError(false);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setOptionsError(true);
      });
    return () => controller.abort();
  }, [retry, view]);

  useEffect(() => {
    if (view === "assistant") return;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => {
      Promise.all([
        fetchRecords(query, page + 1, size, sort, controller.signal),
        view === "dashboard" ? fetchOverview(query, controller.signal) : Promise.resolve(null),
      ])
        .then(([list, overview]) => {
          if (!controller.signal.aborted)
            setState({ key: requestKey, data: { list, overview }, error: false });
        })
        .catch((error: unknown) => {
          if (!controller.signal.aborted) {
            if (error instanceof ApiError && error.status === 401) return;
            setState({ key: requestKey, data: null, error: true });
          }
        });
    }, 200);
    return () => {
      clearTimeout(timeout);
      controller.abort();
    };
  }, [query, page, size, sort, view, requestKey]);
  const loading = state?.key !== requestKey;
  const result = loading ? null : state?.data;
  const unavailable = !loading && state?.error;
  const period = formatPeriod(filters, locale, t("allPeriod"));
  const reference = options?.data_referencia ?? "";
  const date = reference
    ? new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeZone: "UTC" }).format(
        new Date(reference + "T00:00:00Z"),
      )
    : "—";
  const updated = options?.ultima_atualizacao
    ? new Intl.DateTimeFormat(locale, {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "America/Sao_Paulo",
      }).format(new Date(options.ultima_atualizacao))
    : "—";
  function changeFilters(next: Filters) {
    writeFilters(next);
    setPagination({ query: buildApiFilters(next).toString(), page: 0, sort });
  }
  async function exportFile(format: "csv" | "pdf") {
    setExporting(format);
    setExportError(false);
    try {
      if (format === "csv") await exportLiveCsv(query, sort);
      else {
        const records = await fetchAllRecords(query, sort);
        await exportProcurementPdf(
          records,
          locale,
          period,
          updated,
          [...new URLSearchParams(query).entries()]
            .map(([key, value]) => key + ": " + value)
            .join(" | "),
          date,
          false,
          result?.overview?.summary,
        );
      }
    } catch {
      setExportError(true);
    } finally {
      setExporting(null);
    }
  }
  const title =
    view === "dashboard"
      ? "workspaceTitle"
      : view === "processes"
        ? "processesTitle"
        : "assistantTitle";
  const description =
    view === "dashboard"
      ? "workspaceDescription"
      : view === "processes"
        ? "processesDescription"
        : "assistantDescription";
  return (
    <div className="workspace">
      <header className="workspace-heading">
        <div>
          <p className="eyebrow">{t("publicAccess")}</p>
          <h1>{t(title)}</h1>
          <p className="description">{t(description)}</p>
        </div>
        <div className="workspace-heading-actions">
          {options && (
            <span className="data-chip">
              <CalendarDays size={15} />
              {t("referenceDate")} · {date}
            </span>
          )}
          {view === "dashboard" && !assistantOpen && (
            <Button onClick={() => setAssistantOpen(true)}>
              <PanelRightOpen size={18} />
              {t("showAssistant")}
            </Button>
          )}
        </div>
      </header>
      <div
        className={`workspace-grid ${view === "dashboard" && assistantOpen ? "with-assistant" : ""}`}
      >
        {view !== "assistant" && (
          <div className="workspace-main">
            {options && (
              <FilterBar
                filters={filters}
                records={[]}
                options={options}
                onChange={changeFilters}
              />
            )}
            {optionsError || unavailable ? (
              <StatePanel
                state="error"
                action={
                  <Button
                    onClick={() => {
                      setOptionsError(false);
                      setRetry((value) => value + 1);
                    }}
                  >
                    {t("retry")}
                  </Button>
                }
              />
            ) : loading || !options || !result ? (
              <StatePanel state="loading" />
            ) : (
              <>
                <div className="filter-summary" aria-live="polite">
                  <Filter size={15} />
                  <span>
                    {result.list.total} {t("filteredRecords")}
                  </span>
                  <span>
                    {t("selectedPeriod")} · {period}
                  </span>
                  <span>
                    {t("lastUpdated")} · {updated}
                  </span>
                </div>
                <div className="export-actions">
                  <Button
                    className="secondary"
                    disabled={!!exporting}
                    onClick={() => exportFile("csv")}
                  >
                    <Download size={16} />
                    {t(exporting === "csv" ? "exporting" : "downloadCsv")}
                  </Button>
                  <Button
                    className="secondary"
                    disabled={!!exporting}
                    onClick={() => exportFile("pdf")}
                  >
                    <FileText size={16} />
                    {t(exporting === "pdf" ? "exporting" : "downloadPdf")}
                  </Button>
                  {exportError && (
                    <p role="alert" className="field-error">
                      {t("exportFailed")}
                    </p>
                  )}
                  {result.list.total > 50000 && (
                    <p className="field-error">
                      {locale === "pt-BR"
                        ? "O CSV é limitado a 50.000 linhas pela API."
                        : "The API limits CSV export to 50,000 records."}
                    </p>
                  )}
                </div>
                {view === "dashboard" && result.overview && (
                  <>
                    <ProcurementIndicators records={[]} summary={result.overview.summary} />
                    <ProcurementCharts
                      records={[]}
                      allRecords={[]}
                      remote={result.overview.charts}
                      total={result.overview.total}
                    />
                  </>
                )}
                <ProcurementTable
                  key={query}
                  records={result.list.records}
                  preview={view === "dashboard"}
                  allHref={`/processos${params.size ? "?" + params.toString() : ""}`}
                  remote={{
                    total: result.list.total,
                    page: result.list.page - 1,
                    sort,
                    onPage: (next) => setPagination({ query, page: next, sort }),
                    onSort: (next) => setPagination({ query, page: 0, sort: next }),
                  }}
                />
              </>
            )}
          </div>
        )}
        {view !== "processes" && (
          <div
            className={view === "assistant" ? "full-assistant-wrap" : "assistant-column"}
            hidden={view === "dashboard" && !assistantOpen}
          >
            <ProcurementAssistant
              available={false}
              onQuery={() => ({ count: 0, message: "requestUnavailable" })}
              onClose={() => setAssistantOpen(false)}
              full={view === "assistant"}
            />
          </div>
        )}
      </div>
    </div>
  );
}
