"use client";
import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { CalendarDays, Filter, PanelRightOpen, Download, FileText } from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import {
  emptyFilters,
  filterRecords,
  procedures,
  referenceDate,
  unitLabel,
  type Filters,
  type ProcurementRecord,
} from "@/lib/procurement";
import { exportProcurementCsv, exportProcurementPdf } from "@/lib/procurement-export";
import { ProcurementIndicators, ProcurementCharts } from "./procurement-charts";
import { ProcurementTable } from "./procurement-table";
import { ProcurementAssistant, type QuickQuery } from "./procurement-assistant";
import { Button } from "./ui";
import { PublicDataState } from "./public-page";
import { FilterBar } from "./procurement-filters";
import { demoMode } from "@/lib/api";
import { LiveProcurementWorkspace } from "./live-procurement-workspace";
import type { MessageKey } from "@/lib/translations";

type View = "dashboard" | "processes" | "assistant";
const filterKeys = Object.keys(emptyFilters) as (keyof Filters)[];

function DemoProcurementWorkspace({
  records,
  updatedAt,
  view,
}: {
  records: ProcurementRecord[];
  updatedAt: string | null;
  view: View;
}) {
  const { t, locale } = useLanguage();
  const params = useSearchParams();
  const filters = Object.fromEntries(
    filterKeys.map((key) => [key, params.get(key) ?? ""]),
  ) as Filters;
  const [assistantOpen, setAssistantOpen] = useState(true);
  const [hasQuery, setHasQuery] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState(false);
  const available = records.length > 0;
  const filtered = filterRecords(records, filters, locale);
  const day = (value: string) =>
    new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeZone: "UTC" }).format(
      new Date(value + "T00:00:00Z"),
    );
  const date = day(referenceDate);
  const updated = updatedAt
    ? new Intl.DateTimeFormat(locale, {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "America/Sao_Paulo",
      }).format(new Date(updatedAt))
    : "—";
  const period =
    filters.month &&
    /^\d{4}-\d{2}$/.test(filters.month) &&
    Number(filters.month.slice(5)) >= 1 &&
    Number(filters.month.slice(5)) <= 12
      ? new Intl.DateTimeFormat(locale, { month: "long", year: "numeric", timeZone: "UTC" }).format(
          new Date(filters.month + "-01T00:00:00Z"),
        )
      : filters.from || filters.to
        ? `${filters.from || "…"} – ${filters.to || "…"}`
        : t("allPeriod");

  function setFilters(next: Filters) {
    const url = new URL(window.location.href);
    for (const key of filterKeys) {
      if (next[key]) url.searchParams.set(key, next[key]);
      else url.searchParams.delete(key);
    }
    window.history.replaceState(null, "", url);
  }
  function applyQuery(query: QuickQuery) {
    const queryFilters: Record<QuickQuery, Partial<Filters>> = {
      showAll: emptyFilters,
      showAlerts: { status: "alert" },
      showActive: { status: "active" },
      showClosed: { status: "closed" },
      showActiveAuctions: { procedure: "auction", status: "active" },
    };
    const next = { ...filters, ...queryFilters[query] };
    setFilters(next);
    setHasQuery(true);
    const messages: Record<QuickQuery, MessageKey> = {
      showAlerts: "alertAnswer",
      showActive: "activeAnswer",
      showAll: "allAnswer",
      showClosed: "closedAnswer",
      showActiveAuctions: "activeAuctionsAnswer",
    };
    return { count: filterRecords(records, next, locale).length, message: messages[query] };
  }
  async function exportPdf() {
    setExporting(true);
    setExportError(false);
    const summary = [
      filters.procedure &&
        `${t("procedure")}: ${procedures.find((p) => p === filters.procedure) ? t(filters.procedure as (typeof procedures)[number]) : filters.procedure}`,
      filters.status &&
        `${t("status")}: ${filters.status.startsWith("stage:") ? filters.status.slice(6) : t((["active", "alert", "closed", "unknown"].includes(filters.status) ? filters.status : "unknown") as "active" | "alert" | "closed" | "unknown")}`,
      filters.unit && `${t("unit")}: ${unitLabel(filters.unit, locale)}`,
      filters.purchaseType &&
        `${t("purchaseType")}: ${["goods", "services", "unknown"].includes(filters.purchaseType) ? t(filters.purchaseType as "goods" | "services" | "unknown") : filters.purchaseType}`,
      filters.search && `${t("search")}: ${filters.search}`,
    ]
      .filter(Boolean)
      .join(" | ");
    try {
      await exportProcurementPdf(filtered, locale, period, updated, summary, date);
    } catch {
      setExportError(true);
    } finally {
      setExporting(false);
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
  const tableKey = JSON.stringify(filters);
  return (
    <div className="workspace">
      <header className="workspace-heading">
        <div>
          <p className="eyebrow">{t("publicAccess")}</p>
          <h1>{t(title)}</h1>
          <p className="description">{t(description)}</p>
        </div>
        <div className="workspace-heading-actions">
          {available && (
            <span className="data-chip">
              <CalendarDays size={15} />
              {t("demoData")} · {date}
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
            {available ? (
              <>
                <FilterBar filters={filters} records={records} onChange={setFilters} />
                <div className="filter-summary" aria-live="polite">
                  <Filter size={15} aria-hidden />
                  <span>
                    {filtered.length} {t("filteredRecords")}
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
                    onClick={() => exportProcurementCsv(filtered, locale)}
                  >
                    <Download size={16} />
                    {t("downloadCsv")}
                  </Button>
                  <Button className="secondary" onClick={exportPdf} disabled={exporting}>
                    <FileText size={16} />
                    {t(exporting ? "exporting" : "downloadPdf")}
                  </Button>
                  {exportError && (
                    <p role="alert" className="field-error">
                      {t("exportFailed")}
                    </p>
                  )}
                </div>
                {view === "dashboard" && (
                  <>
                    <ProcurementIndicators records={filtered} />
                    <ProcurementCharts records={filtered} allRecords={records} />
                  </>
                )}
                <ProcurementTable
                  key={tableKey}
                  records={filtered}
                  preview={view === "dashboard"}
                  allHref={`/processos${params.size ? "?" + params.toString() : ""}`}
                />
              </>
            ) : (
              <PublicDataState emptyTitle="dataUnavailable" emptyDescription="integrationPending" />
            )}
          </div>
        )}
        {view !== "processes" && (
          <div
            className={view === "assistant" ? "full-assistant-wrap" : "assistant-column"}
            hidden={view === "dashboard" && !assistantOpen}
          >
            <ProcurementAssistant
              available={available}
              onQuery={applyQuery}
              onClose={() => setAssistantOpen(false)}
              full={view === "assistant"}
            />
            {view === "assistant" && hasQuery && available && (
              <ProcurementTable key={tableKey} records={filtered} />
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export function ProcurementWorkspace(props: {
  records: ProcurementRecord[];
  updatedAt: string | null;
  view: View;
}) {
  return demoMode ? (
    <DemoProcurementWorkspace {...props} />
  ) : (
    <LiveProcurementWorkspace view={props.view} />
  );
}
