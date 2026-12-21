import { readFile } from "node:fs/promises";
import path from "node:path";
import { demoMode } from "./api";
import type { ProcurementRecord } from "./procurement";

const sources = [
  ["pregao_mock.csv", "auction"],
  ["dispensa_mock.csv", "directAward"],
  ["inexigibilidade_mock.csv", "nonCompetitive"],
] as const;

export async function loadDemoProcurement(): Promise<ProcurementRecord[]> {
  if (!demoMode) return [];
  const records = await Promise.all(sources.map(async ([file, procedure]) => {
    const csv = await readFile(path.resolve(process.cwd(), "../data/mock", file), "utf8");
    // The fixtures use quoted, semicolon-delimited fields without multiline values.
    return csv.trim().split(/\r?\n/).slice(1).map(line => {
      const fields = line.slice(1, -1).split('";"').map(value => value.replace(/""/g, '"'));
      return {
        procedure, id: fields[1], subject: fields[2], unit: fields[3],
        openedAt: fields[4], estimatedCents: fields[6] ? Math.round(Number(fields[6]) * 100) : null,
        status: fields[9], lastMovement: fields[12],
      };
    });
  }));
  return records.flat();
}
