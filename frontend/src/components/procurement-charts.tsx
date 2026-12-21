"use client";
import { Activity, Wallet, Clock3, AlertTriangle } from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import { getIndicators, procedures, type ProcurementRecord } from "@/lib/procurement";

export function ProcurementIndicators({ records }: { records: ProcurementRecord[] }) {
  const { t, locale } = useLanguage();
  const data = getIndicators(records);
  const number = new Intl.NumberFormat(locale);
  const money = new Intl.NumberFormat(locale, { style: "currency", currency: "BRL", notation: "compact", maximumFractionDigits: 1 });
  const cards = [
    { title: "activeProcesses", value: number.format(data.active), detail: "", icon: Activity },
    { title: "estimatedValue", value: money.format(data.cents / 100), detail: data.missingValues ? `${data.missingValues} · ${t("notAvailable")}` : "", icon: Wallet },
    { title: "averageOpen", value: data.averageDays === null ? "—" : `${number.format(data.averageDays)} ${t("days")}`, detail: data.missingDays ? `${data.missingDays} · ${t("notAvailable")}` : "", icon: Clock3 },
    { title: "inactivity", value: number.format(data.alerts), detail: t("over15Days"), icon: AlertTriangle },
  ] as const;
  return <div className="metric-grid">
    {cards.map(({ title, value, detail, icon: Icon }) => <section className="panel metric" key={title}>
      <div className="metric-top"><span>{t(title)}</span><span className={title === "inactivity" ? "metric-icon metric-alert" : "metric-icon"}><Icon size={18} aria-hidden /></span></div>
      <strong title={value}>{value}</strong>{detail && <small>{detail}</small>}
    </section>)}
  </div>;
}

export function ProcurementCharts({ records }: { records: ProcurementRecord[] }) {
  const { t, locale } = useLanguage();
  const groups = procedures.map(procedure => ({ procedure, count: records.filter(record => record.procedure === procedure).length }));
  const months = Array.from({ length: 12 }, (_, index) => {
    const key = `2026-${String(index + 1).padStart(2, "0")}`;
    return {
      key, label: new Intl.DateTimeFormat(locale, { month: "short", timeZone: "UTC" }).format(new Date(`${key}-01T00:00:00Z`)),
      count: records.filter(record => record.openedAt.startsWith(key)).length,
    };
  });
  const max = Math.max(1, ...months.map(month => month.count));
  return <div className="chart-grid">
    <section className="panel chart-card"><h2>{t("byProcedure")}</h2>
      <div className="distribution">{groups.map(group => <div key={group.procedure} className="distribution-row">
        <div><span>{t(group.procedure)}</span><strong>{group.count}</strong></div>
        <div className="distribution-track"><div className={`bar-${group.procedure}`} style={{ width: `${records.length ? group.count / records.length * 100 : 0}%` }} /></div>
      </div>)}</div>
    </section>
    <section className="panel chart-card"><h2>{t("monthlyEvolution")}</h2><p>{t("openedProcesses")}</p>
      <div className="monthly-chart">{months.map(month => <div className="month-column" key={month.key} title={`${month.label}: ${month.count}`} aria-label={`${month.label}: ${month.count}`}>
        <span className="month-value">{month.count}</span><div className="month-track"><span style={{ height: `${month.count / max * 100}%` }} /></div><small>{month.label.replace(".", "")}</small>
      </div>)}</div>
    </section>
  </div>;
}
