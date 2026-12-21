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
  const money = new Intl.NumberFormat(locale, { style: "currency", currency: "BRL" });
  const date = (value: string) =>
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
        <table className="procurement-table">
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
              <th>{t("status")}</th>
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
                  <td>{subjectLabel(record, locale)}</td>
                  <td>{t(record.procedure)}</td>
                  <td className="money">
                    {record.estimatedCents === null
                      ? "—"
                      : money.format(record.estimatedCents / 100)}
                  </td>
                  <td>
                    <span className={`status-chip status-${statusKey(record)}`}>
                      {t(statusKey(record))}
                    </span>
                  </td>
                </tr>
                {selected === record.procedure + ":" + record.id && (
                  <tr>
                    <td colSpan={5}>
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
                            <dt>{t("openingDate")}</dt>
                            <dd>{date(record.openedAt)}</dd>
                          </div>
                          <div>
                            <dt>{t("lastMovement")}</dt>
                            <dd>{date(record.lastMovement)}</dd>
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
                <td colSpan={5} className="table-empty">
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
