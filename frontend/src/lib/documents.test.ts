import { describe, expect, it } from "vitest";
import { ApiError } from "./api";
import { documentErrorKey, hasPending, maxPdfMb, validatePdf, type RagDocument } from "./documents";

const file = (name: string, bytes: number) => {
  const f = new File(["x"], name);
  Object.defineProperty(f, "size", { value: bytes });
  return f;
};

describe("documentos do assistente", () => {
  it("só aceita PDF não vazio e dentro do limite", () => {
    expect(validatePdf(file("lei.pdf", 10))).toBeNull();
    expect(validatePdf(file("LEI.PDF", 10))).toBeNull();
    expect(validatePdf(file("dados.csv", 10))).toBe("invalidFile");
    expect(validatePdf(file("lei.pdf", 0))).toBe("emptyFile");
    expect(validatePdf(file("lei.pdf", (maxPdfMb + 1) * 1024 * 1024))).toBe("fileTooLarge");
  });
  it("traduz conflito e PDF inválido; o resto segue o padrão da API", () => {
    expect(documentErrorKey(new ApiError(409, "requestFailed"))).toBe("docConflict");
    expect(documentErrorKey(new ApiError(422, "requestFailed"))).toBe("docInvalidPdf");
    expect(documentErrorKey(new ApiError(401, "sessionExpired"))).toBe("sessionExpired");
    expect(documentErrorKey(new Error("x"))).toBe("requestFailed");
  });
  it("detecta indexação em andamento para continuar consultando", () => {
    const doc = { status: "INDEXADO" } as RagDocument;
    expect(hasPending([doc])).toBe(false);
    expect(hasPending([doc, { ...doc, status: "INDEXANDO" }])).toBe(true);
  });
});
