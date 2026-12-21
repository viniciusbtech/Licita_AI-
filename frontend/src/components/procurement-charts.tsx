"use client";
import { Activity, Wallet, Clock3, AlertTriangle } from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import {
  daysSince,
  getIndicators,
  isActive,
  isAlert,
  procedures,
  stageNameLabel,
  type ProcurementRecord,
  type IndicatorSummary,
  type ChartData,
} from "@/lib/procurement";
import type { MessageKey } from "@/lib/translations";
import { monthRange } from "@/lib/procurement-query";

export function ProcurementIndicators({
  records,
  summary,
}: {
  records: ProcurementRecord[];
  summary?: IndicatorSummary;
}) {
  const { t, locale } = useLanguage();
  const data = summary ?? getIndicators(records);
  const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 });
  const money = new Intl.NumberFormat(locale, {
    style: "currency",
    currency: "BRL",
    notation: "compact",
    maximumFractionDigits: 1,
  });
  const exactMoney = new Intl.NumberFormat(locale, { style: "currency", currency: "BRL" });
  const alertDetail =
    locale === "pt-BR"
      ? `Mais de ${data.alertThreshold} dias sem movimentação`
      : `Over ${data.alertThreshold} days without activity`;
  const cards = [
    {
      title: "activeProcesses",
      value: number.format(data.active),
      detail: "",
      icon: Activity,
      tooltip: number.format(data.active),
    },
    {
      title: "estimatedValue",
      value: money.format(data.cents / 100),
      detail: data.missingValues ? `${data.missingValues} · ${t("notCalculated")}` : "",
      icon: Wallet,
      tooltip: exactMoney.format(data.cents / 100),
    },
    {
      title: "averageOpen",
      value: data.averageDays === null ? "—" : `${number.format(data.averageDays)} ${t("days")}`,
      detail: data.missingDays ? `${data.missingDays} · ${t("notCalculated")}` : "",
      icon: Clock3,
      tooltip: "",
    },
    {
      title: "inactivity",
      value: number.format(data.alerts),
      detail: [
        alertDetail,
        data.alertsFromOpening ? `${data.alertsFromOpening} · ${t("sinceOpening")}` : "",
        data.missingAlerts ? `${data.missingAlerts} · ${t("notCalculated")}` : "",
      ]
        .filter(Boolean)
        .join(" · "),
      icon: AlertTriangle,
      tooltip: "",
    },
  ] as const;
  return (
    <div className="metric-grid">
      {cards.map(({ title, value, detail, icon: Icon, tooltip }) => (
        <section className="panel metric" key={title}>
          <div className="metric-top">
            <span>{t(title)}</span>
            <span className={title === "inactivity" ? "metric-icon metric-alert" : "metric-icon"}>
              <Icon size={18} aria-hidden />
            </span>
          </div>
          <strong title={tooltip || value}>{value}</strong>
          {detail && <small>{detail}</small>}
        </section>
      ))}
    </div>
  );
}

type Group = { key: string; label: string; count: number; className?: string };
function Distribution({
  title,
  groups,
  total,
  description,
}: {
  title: string;
  groups: Group[];
  total: number;
  description?: string;
}) {
  return (
    <section className="panel chart-card">
      <h2>{title}</h2>
      {description && <p>{description}</p>}
      <div className="distribution" tabIndex={0} role="region" aria-label={title}>
        {groups.map((group) => (
          <div key={group.key} className="distribution-row">
            <div>
              <span>{group.label}</span>
              <strong>{group.count}</strong>
            </div>
            <div className="distribution-track" aria-hidden>
              <div
                className={group.className ?? "bar-auction"}
                style={{ width: `${total ? (group.count / total) * 100 : 0}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
function localCharts(records: ProcurementRecord[], allRecords: ProcurementRecord[]): ChartData {
  const procedure = procedures.map((key) => ({
    key,
    count: records.filter((record) => record.procedure === key).length,
  }));
  const types = (["goods", "services", "unknown"] as const)
    .map((key) => ({ key, count: records.filter((record) => record.purchaseType === key).length }))
    .filter((item) => item.key !== "unknown" || item.count);
  const stages = [...new Set(allRecords.map((record) => record.status))]
    .map((key) => ({ key, count: records.filter((record) => record.status === key).length }))
    .sort((a, b) => b.count - a.count || a.key.localeCompare(b.key));
  const months = [
    ...new Set(
      allRecords
        .map((record) => record.openedAt.slice(0, 7))
        .filter((value) => /^\d{4}-\d{2}$/.test(value)),
    ),
  ]
    .sort()
    .map((key) => ({
      key,
      count: records.filter((record) => record.openedAt.startsWith(key)).length,
    }));
  const active = records.filter(isActive);
  const groups = new Map<string, ProcurementRecord[]>();
  for (const record of active) {
    const key = record.status + " · " + record.sector;
    const current = groups.get(key) ?? [];
    current.push(record);
    groups.set(key, current);
  }
  const bottlenecks = [...groups.entries()]
    .map(([key, items]) => {
      const days = items
        .map((record) => daysSince(record.stageEnteredAt))
        .filter((value): value is number => value !== null);
      return {
        key,
        stage: items[0].status,
        sector: items[0].sector,
        count: items.length,
        days: days.length ? days.reduce((a, b) => a + b, 0) / days.length : null,
        alerts: items.filter(isAlert).length,
      };
    })
    .sort((a, b) => (b.days ?? -1) - (a.days ?? -1));
  return { procedure, types, stages, months, bottlenecks };
}
export function ProcurementCharts({
  records,
  allRecords,
  remote,
  total,
}: {
  records: ProcurementRecord[];
  allRecords: ProcurementRecord[];
  remote?: ChartData;
  total?: number;
}) {
  const { t, locale } = useLanguage();
  const data = remote ?? localCharts(records, allRecords);
  const n = total ?? records.length;
  const groups = data.procedure.map((group) => ({
    key: group.key,
    label: procedures.includes(group.key as (typeof procedures)[number])
      ? t(group.key as MessageKey)
      : group.key,
    count: group.count,
    className: `bar-${group.key}`,
  }));
  const types = data.types.map((group) => ({
    key: group.key,
    label: t(group.key as "goods" | "services" | "unknown"),
    count: group.count,
    className: group.key === "services" ? "bar-directAward" : "bar-auction",
  }));
  const stages = data.stages.map((group) => ({
    key: group.key,
    label: stageNameLabel(group.key, locale),
    count: group.count,
  }));
  const months = data.months.map((month) => ({
    ...month,
    label: new Intl.DateTimeFormat(locale, {
      month: "short",
      year: data.months.length > 12 ? "2-digit" : undefined,
      timeZone: "UTC",
    }).format(new Date(month.key + "-01T00:00:00Z")),
  }));
  const max = Math.max(1, ...months.map((month) => month.count));
  const maxDays = Math.max(1, ...data.bottlenecks.map((stage) => stage.days ?? 0));
  return (
    <div className="chart-grid">
      <Distribution title={t("byProcedure")} groups={groups} total={n} />
      <Distribution title={t("byType")} groups={types} total={n} />
      <section className="panel chart-card">
        <h2>{t("monthlyEvolution")}</h2>
        <p>{t("openedProcesses")}</p>
        <div
          className="monthly-chart"
          tabIndex={0}
          role="region"
          aria-label={t("monthlyEvolution")}
        >
          {months.map((month) => (
            <div
              className="month-column"
              key={month.key}
              title={`${month.label}: ${month.count}`}
              aria-label={`${month.label}: ${month.count}`}
            >
              <span className="month-value">{month.count}</span>
              <div className="month-track">
                <span style={{ height: `${(month.count / max) * 100}%` }} />
              </div>
              <small>{month.label.replace(".", "")}</small>
            </div>
          ))}
        </div>
      </section>
      <Distribution
        title={t("byStage")}
        description={t("stageChartHelp")}
        groups={stages}
        total={n}
      />
      <section className="panel chart-card bottlenecks-card">
        <h2>{t("bottlenecks")}</h2>
        <p>
          {t("bottleneckHelp")}
        </p>
        <div
          className="distribution"
          role="region"
          tabIndex={0}
          aria-label={t("bottlenecks")}
        >
          {data.bottlenecks.map((stage) => (
            <div className="distribution-row" key={stage.key}>
              <div>
                <span>
                  {stageNameLabel(stage.stage, locale)} · {stage.count} {t("active")}
                </span>
                <strong>
                  {stage.days === null
                    ? "—"
                    : new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(
                        stage.days,
                      ) +
                      " " +
                      t("days")}
                </strong>
              </div>
              <div className="distribution-track" aria-hidden>
                <div
                  className="bar-directAward"
                  style={{ width: `${((stage.days ?? 0) / maxDays) * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
