import { downloadCsv } from "./download";
import {
  getIndicators,
  stageLabel,
  subjectLabel,
  unitLabel,
  type ProcurementRecord,
  type IndicatorSummary,
} from "./procurement";
import { messages, type Locale } from "./translations";

function reportRows(records: ProcurementRecord[], locale: Locale) {
  const t = messages[locale];
  const headers = [
    t.number,
    t.subject,
    t.procedure,
    t.purchaseType,
    t.unit,
    t.recordStatus,
    t.openingDate,
    t.lastMovement,
    t.value,
  ];
  const rows = records.map((record) => [
    record.id,
    subjectLabel(record, locale),
    t[record.procedure],
    t[record.purchaseType],
    unitLabel(record.unit, locale),
    stageLabel(record, locale),
    record.openedAt,
    record.lastMovement,
    record.estimatedCents === null ? "" : (record.estimatedCents / 100).toFixed(2),
  ]);
  return { headers, rows };
}

export function exportProcurementCsv(records: ProcurementRecord[], locale: Locale) {
  const { headers, rows } = reportRows(records, locale);
  downloadCsv(headers, rows, "licita-processos.csv");
}

export async function exportProcurementPdf(
  records: ProcurementRecord[],
  locale: Locale,
  period: string,
  updated: string,
  filterSummary: string,
  reference: string,
  demo = true,
  summary?: IndicatorSummary,
) {
  const [{ jsPDF }, { autoTable }] = await Promise.all([
    import("jspdf"),
    import("jspdf-autotable"),
  ]);
  const t = messages[locale];
  const { headers, rows } = reportRows(records, locale);
  const indicators = summary ?? getIndicators(records);
  const doc = new jsPDF({ orientation: "landscape", unit: "mm", format: "a4" });
  const money = new Intl.NumberFormat(locale, { style: "currency", currency: "BRL" });
  doc.setFontSize(18);
  doc.setTextColor(17, 106, 103);
  doc.text(t.reportTitle, 14, 16);
  doc.setFontSize(10);
  doc.setTextColor(40, 55, 63);
  doc.text(
    `${demo ? t.demoData + " | " : ""}${t.referenceDate}: ${reference} | ${t.lastUpdated}: ${updated}`,
    14,
    24,
  );
  const filterLines = doc.splitTextToSize(`${t.selectedPeriod}: ${period} | ${filterSummary}`, 265);
  doc.text(filterLines, 14, 30);
  const statsY = 30 + filterLines.length * 5;
  doc.text(
    `${records.length} ${t.filteredRecords} | ${t.activeProcesses}: ${indicators.active} | ${t.estimatedValue}: ${money.format(indicators.cents / 100)} | ${t.inactivity}: ${indicators.alerts}`,
    14,
    statsY,
  );
  autoTable(doc, {
    head: [headers],
    body: rows,
    startY: statsY + 5,
    theme: "striped",
    styles: { fontSize: 7, cellPadding: 2, overflow: "linebreak" },
    headStyles: { fillColor: [17, 106, 103] },
    margin: { top: 12, bottom: 13 },
    showHead: "everyPage",
    didDrawPage: () => {
      doc.setFontSize(8);
      doc.setTextColor(80, 100, 110);
      doc.text(`Licita_AI · ${t.page} ${doc.getCurrentPageInfo().pageNumber}`, 14, 202);
    },
  });
  doc.save("licita-relatorio.pdf");
}
