"use client";
import { useState } from "react";
import { Search, RotateCcw, SlidersHorizontal, ChevronDown } from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import {
  emptyFilters,
  procedures,
  stageLabel,
  stageNameLabel,
  unitLabel,
  type Filters,
  type ProcurementRecord,
} from "@/lib/procurement";
import type { FilterOptions } from "@/lib/procurement-api";
import { monthRange } from "@/lib/procurement-query";
export function FilterBar({
  filters,
  records,
  onChange,
  options,
}: {
  filters: Filters;
  records: ProcurementRecord[];
  onChange: (next: Filters) => void;
  options?: FilterOptions;
}) {
  const { t, locale } = useLanguage();
  const [mobileOpen, setMobileOpen] = useState(false);
  const units = options?.demandantes ?? [...new Set(records.map((record) => record.unit))].sort();
  const stages = options
    ? options.situacoes.map((item) => [item.situacao, stageNameLabel(item.situacao, locale)])
    : [
        ...new Map(records.map((record) => [record.status, stageLabel(record, locale)])).entries(),
      ].sort((a, b) => a[1].localeCompare(b[1], locale));
  const months = options
    ? monthRange(options.periodo.inicio, options.periodo.fim)
    : [...new Set(records.map((record) => record.openedAt.slice(0, 7)).filter(Boolean))].sort();
  function update(key: keyof Filters, value: string) {
    onChange({ ...filters, [key]: value });
  }
  return (
    <div className="filter-shell">
      <button
        type="button"
        className="panel mobile-filter-toggle"
        aria-expanded={mobileOpen}
        aria-controls="workspace-filter-controls"
        onClick={() => setMobileOpen(!mobileOpen)}
      >
        <SlidersHorizontal size={18} />
        {t("filtersLabel")}
        <ChevronDown size={17} />
      </button>
      <section
        id="workspace-filter-controls"
        className={`panel workspace-filters ${mobileOpen ? "mobile-expanded" : ""}`}
        aria-label={t("filtersLabel")}
      >
        <label className="search-filter">
          <span>{t("search")}</span>
          <div className="filter-search">
            <Search size={17} aria-hidden />
            <input
              maxLength={100}
              value={filters.search}
              onChange={(event) => update("search", event.target.value)}
              placeholder={t("searchPlaceholder")}
            />
          </div>
        </label>
        <label>
          <span>{t("procedure")}</span>
          <select
            value={filters.procedure}
            onChange={(event) => update("procedure", event.target.value)}
          >
            <option value="">{t("allProcedures")}</option>
            {procedures.map((procedure) => (
              <option key={procedure} value={procedure}>
                {t(procedure)}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>{t("status")}</span>
          <select value={filters.status} onChange={(event) => update("status", event.target.value)}>
            <option value="">{t("allStatuses")}</option>
            {(["active", "alert", "closed", "unknown"] as const).map((status) => (
              <option key={status} value={status}>
                {t(status)}
              </option>
            ))}
            <optgroup label={t("recordStatus")}>
              {stages.map(([stage, label]) => (
                <option key={stage} value={"stage:" + stage}>
                  {label}
                </option>
              ))}
            </optgroup>
          </select>
        </label>
        <label>
          <span>{t("unit")}</span>
          <select value={filters.unit} onChange={(event) => update("unit", event.target.value)}>
            <option value="">{t("allUnits")}</option>
            {units.map((unit) => (
              <option key={unit} value={unit}>
                {unitLabel(unit, locale)}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>{t("purchaseType")}</span>
          <select
            value={filters.purchaseType}
            onChange={(event) => update("purchaseType", event.target.value)}
          >
            <option value="">{t("allTypes")}</option>
            {(options
              ? (["goods", "services"] as const)
              : (["goods", "services", "unknown"] as const)
            ).map((type) => (
              <option key={type} value={type}>
                {t(type)}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>{t("period")}</span>
          <select
            value={filters.month}
            onChange={(event) =>
              onChange({ ...filters, month: event.target.value, from: "", to: "" })
            }
          >
            <option value="">{t("allMonths")}</option>
            {months.map((month) => (
              <option key={month} value={month}>
                {new Intl.DateTimeFormat(locale, {
                  month: "long",
                  year: "numeric",
                  timeZone: "UTC",
                }).format(new Date(month + "-01T00:00:00Z"))}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>{t("startDate")}</span>
          <input
            type="date"
            value={filters.from}
            max={filters.to || undefined}
            onChange={(event) => onChange({ ...filters, month: "", from: event.target.value })}
          />
        </label>
        <label>
          <span>{t("endDate")}</span>
          <input
            type="date"
            value={filters.to}
            min={filters.from || undefined}
            onChange={(event) => onChange({ ...filters, month: "", to: event.target.value })}
          />
        </label>
        <button
          className="text-link clear-filters"
          type="button"
          onClick={() => onChange(emptyFilters)}
        >
          <RotateCcw size={15} />
          {t("clearFilters")}
        </button>
      </section>
    </div>
  );
}
