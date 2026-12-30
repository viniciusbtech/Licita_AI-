"use client";
import { Fragment, useState } from "react";
import { ArrowDownUp, ChevronLeft, ChevronRight } from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import {
  stageLabel,
  statusKey,
  subjectLabel,
  unitLabel,
  type ProcurementRecord,
  type ProcurementSort,
} from "@/lib/procurement";
import Link from "next/link";

export function ProcurementTable({
  records,
  preview = false,
  allHref = "/processos",
  remote,
}: {
  records: ProcurementRecord[];
  preview?: boolean;
  allHref?: string;
  remote?: {
    total: number;
    page: number;
    sort: ProcurementSort;
    onPage: (page: number) => void;
    onSort: (sort: ProcurementSort) => void;
  };
}) {
  const { t, locale } = useLanguage();
  const [localPage, setLocalPage] = useState(0);
  const page = remote?.page ?? localPage;
  const setPage = remote?.onPage ?? setLocalPage;
  const [localSort, setLocalSort] = useState<ProcurementSort>("default");
  const sort = remote?.sort ?? localSort;
  const setSort = remote?.onSort ?? setLocalSort;
  const [selected, setSelected] = useState<string | null>(null);
  const pageSize = preview ? 5 : 15;
  const sorted =
    remote || sort === "default"
      ? records
      : [...records].sort((a, b) => {
          if (sort === "numberAsc" || sort === "numberDesc")
            return (
              a.id.localeCompare(b.id, locale, { numeric: true }) * (sort === "numberAsc" ? 1 : -1)
            );
          if (a.estimatedCents === null && b.estimatedCents === null) return 0;
          if (a.estimatedCents === null) return 1;
          if (b.estimatedCents === null) return -1;
          return sort === "asc"
            ? a.estimatedCents - b.estimatedCents
            : b.estimatedCents - a.estimatedCents;
        });
  const totalPages = Math.max(1, Math.ceil((remote?.total ?? sorted.length) / pageSize));
  const currentPage = Math.min(page, totalPages - 1);
  const visible = remote
    ? sorted
    : sorted.slice(currentPage * pageSize, (currentPage + 1) * pageSize);
  const columnCount = preview ? 6 : 13;
  const money = new Intl.NumberFormat(locale, { style: "currency", currency: "BRL" });
  const amount = (cents: number | null | undefined) =>
    cents == null ? "—" : money.format(cents / 100);
  const days = (value: number | null | undefined) =>
    value == null ? "—" : `${value.toLocaleString(locale)} ${t("days")}`;
  const date = (value?: string) =>
    value
      ? new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeZone: "UTC" }).format(
          new Date(value + "T00:00:00Z"),
        )
      : "—";

  return (
    <section className="panel records-panel">
      <header className="records-header">
        <div>
          <h2>{t("recordsTitle")}</h2>
          <p>
            {remote?.total ?? records.length} {t("filteredRecords")}
          </p>
        </div>
        {preview && (
          <Link className="text-link" href={allHref}>
            {t("seeAllProcesses")} <ChevronRight size={16} />
          </Link>
        )}
      </header>
      <div className="table-scroll" tabIndex={0} role="region" aria-label={t("recordsTitle")}>
        <table className={`procurement-table${preview ? "" : " procurement-table-full"}`}>
          <thead>
            <tr>
              <th
                aria-sort={
                  sort === "numberAsc" ? "ascending" : sort === "numberDesc" ? "descending" : "none"
                }
              >
                <button
                  className="table-sort"
                  aria-label={t("sortNumber")}
                  onClick={() => {
                    setSort(sort === "numberAsc" ? "numberDesc" : "numberAsc");
                    if (!remote) setPage(0);
                  }}
                >
                  {t("number")} <ArrowDownUp size={14} />
                </button>
              </th>
              <th>{t("subject")}</th>
              <th>{t("procedure")}</th>
              <th>{t("recordUnit")}</th>
              {!preview && <th>{t("purchaseType")}</th>}
              <th
                aria-sort={sort === "asc" ? "ascending" : sort === "desc" ? "descending" : "none"}
              >
                <button
                  className="table-sort"
                  onClick={() => {
                    setSort(sort === "desc" ? "asc" : "desc");
                    if (!remote) setPage(0);
                  }}
                  aria-label={t("sortValue")}
                >
                  {t("value")} <ArrowDownUp size={14} />
                </button>
              </th>
              {!preview && <th>{t("finalValue")}</th>}
              <th>{t("status")}</th>
              {!preview && (
                <>
                  <th>{t("recordStatus")}</th>
                  <th>{t("currentSector")}</th>
                  <th>{t("openingDate")}</th>
                  <th>{t("lastMovement")}</th>
                  <th>{t("daysWithoutMovement")}</th>
                </>
              )}
            </tr>
          </thead>
          <tbody>
            {visible.map((record) => (
              <Fragment key={record.procedure + ":" + record.id}>
                <tr>
                  <td>
                    <button
                      className="text-link record-link"
                      onClick={() =>
                        setSelected(
                          selected === record.procedure + ":" + record.id
                            ? null
                            : record.procedure + ":" + record.id,
                        )
                      }
                      aria-expanded={selected === record.procedure + ":" + record.id}
                    >
                      {record.id}
                    </button>
                  </td>
                  <td className="process-subject">{subjectLabel(record, locale)}</td>
                  <td>{t(record.procedure)}</td>
                  <td>{unitLabel(record.unit, locale)}</td>
                  {!preview && <td>{t(record.purchaseType)}</td>}
                  <td className="money">{amount(record.estimatedCents)}</td>
                  {!preview && <td className="money">{amount(record.finalCents)}</td>}
                  <td>
                    <span className={`status-chip status-${statusKey(record)}`}>
                      {t(statusKey(record))}
                    </span>
                  </td>
                  {!preview && (
                    <>
                      <td className="process-stage">{stageLabel(record, locale)}</td>
                      <td>{record.sector || "—"}</td>
                      <td className="process-date">{date(record.openedAt)}</td>
                      <td className="process-date">{date(record.lastMovement)}</td>
                      <td className="process-date">{days(record.daysWithoutMovement)}</td>
                    </>
                  )}
                </tr>
                {selected === record.procedure + ":" + record.id && (
                  <tr>
                    <td colSpan={columnCount}>
                      <div className="record-details">
                        <strong>{t("recordDetails")}</strong>
                        <dl>
                          <div>
                            <dt>{t("purchaseType")}</dt>
                            <dd>{t(record.purchaseType)}</dd>
                          </div>
                          <div>
                            <dt>{t("unit")}</dt>
                            <dd>{unitLabel(record.unit, locale)}</dd>
                          </div>
                          <div>
                            <dt>{t("recordStatus")}</dt>
                            <dd>{stageLabel(record, locale)}</dd>
                          </div>
                          <div>
                            <dt>{t("currentSector")}</dt>
                            <dd>{record.sector || "—"}</dd>
                          </div>
                          <div>
                            <dt>{t("value")}</dt>
                            <dd>{amount(record.estimatedCents)}</dd>
                          </div>
                          <div>
                            <dt>{t("finalValue")}</dt>
                            <dd>{amount(record.finalCents)}</dd>
                          </div>
                          <div>
                            <dt>{t("openingDate")}</dt>
                            <dd>{date(record.openedAt)}</dd>
                          </div>
                          <div>
                            <dt>{t("lastMovement")}</dt>
                            <dd>{date(record.lastMovement)}</dd>
                          </div>
                          <div>
                            <dt>{t("publicationDate")}</dt>
                            <dd>{date(record.publishedAt)}</dd>
                          </div>
                          <div>
                            <dt>{t("stageEntryDate")}</dt>
                            <dd>{date(record.stageEnteredAt)}</dd>
                          </div>
                          <div>
                            <dt>{t("closingDate")}</dt>
                            <dd>{date(record.closedAt)}</dd>
                          </div>
                          <div>
                            <dt>{t("daysOpen")}</dt>
                            <dd>{days(record.daysOpen)}</dd>
                          </div>
                          <div>
                            <dt>{t("daysWithoutMovement")}</dt>
                            <dd>{days(record.daysWithoutMovement)}</dd>
                          </div>
                          <div>
                            <dt>{t("processingDays")}</dt>
                            <dd>{days(record.processingDays)}</dd>
                          </div>
                        </dl>
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
            {!visible.length && (
              <tr>
                <td colSpan={columnCount} className="table-empty">
                  {t("noFilteredRecords")}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <footer className="table-footer">
        <span>
          {t("page")} {currentPage + 1} {t("of")} {totalPages}
        </span>
        <div>
          <button
            className="icon-button"
            disabled={currentPage === 0}
            onClick={() => setPage(currentPage - 1)}
            aria-label={t("previous")}
          >
            <ChevronLeft size={17} />
          </button>
          <button
            className="icon-button"
            disabled={currentPage >= totalPages - 1}
            onClick={() => setPage(currentPage + 1)}
            aria-label={t("next")}
          >
            <ChevronRight size={17} />
          </button>
        </div>
      </footer>
    </section>
  );
}
