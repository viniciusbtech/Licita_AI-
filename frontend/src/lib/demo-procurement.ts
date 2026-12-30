import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { demoMode } from "./api";
import { daysSince, isActive, type ProcurementRecord } from "./procurement";

const sources = [
  ["pregao_mock.csv", "auction"],
  ["dispensa_mock.csv", "directAward"],
  ["inexigibilidade_mock.csv", "nonCompetitive"],
] as const;

export async function loadDemoProcurement(): Promise<{
  records: ProcurementRecord[];
  updatedAt: string | null;
}> {
  if (!demoMode) return { records: [], updatedAt: null };
  const records = await Promise.all(
    sources.map(async ([file, procedure]) => {
      const source = path.resolve(process.cwd(), "../data/mock", file);
      const [csv, info] = await Promise.all([readFile(source, "utf8"), stat(source)]);
      // The fixtures use quoted, semicolon-delimited fields without multiline values.
      const data = csv
        .trim()
        .split(/\r?\n/)
        .slice(1)
        .map((line) => {
          const fields = line
            .slice(1, -1)
            .split('";"')
            .map((value) => value.replace(/""/g, '"'));
          const record: ProcurementRecord = {
            procedure,
            purchaseType:
              fields[8] === "BENS" ? "goods" : fields[8] === "SERVIÇOS" ? "services" : "unknown",
            id: fields[1],
            subject: fields[2],
            unit: fields[3],
            openedAt: fields[4],
            estimatedCents: fields[6] ? Math.round(Number(fields[6]) * 100) : null,
            status: fields[9],
            lastMovement: fields[12],
            stageEnteredAt: fields[11],
            sector: fields[10],
            synthetic: true,
            finalCents: fields[7] ? Math.round(Number(fields[7]) * 100) : null,
            closedAt: fields[13],
            publishedAt: fields[5],
          };
          const active = isActive(record);
          const opening = daysSince(record.openedAt);
          const closing = daysSince(record.closedAt ?? "");
          return {
            ...record,
            daysOpen: active ? opening : null,
            daysWithoutMovement: active ? daysSince(record.lastMovement) : null,
            processingDays:
              !active && opening !== null && closing !== null && opening >= closing
                ? opening - closing
                : null,
          };
        });
      return { data, modified: info.mtimeMs };
    }),
  );
  return {
    records: records.flatMap((item) => item.data),
    updatedAt: new Date(Math.max(...records.map((item) => item.modified))).toISOString(),
  };
}
