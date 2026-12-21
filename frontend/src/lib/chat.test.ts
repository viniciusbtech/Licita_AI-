import { describe, expect, it } from "vitest";
import { formatCell } from "./chat";

describe("formatCell", () => {
  it("formata reais, datas, anos e ausentes", () => {
    expect(formatCell("valor_total", 1250.5, "pt-BR")).toMatch(/R\$\s1\.250,50/);
    expect(formatCell("data_abertura", "2026-03-01", "pt-BR")).toBe("01/03/2026");
    expect(formatCell("ano", 2026, "pt-BR")).toBe("2026");
    expect(formatCell("valor_final", null, "en")).toBe("—");
  });
});
