// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n";
import { FilterBar } from "./procurement-filters";
import { emptyFilters } from "@/lib/procurement";
import { ProcurementAssistant } from "./procurement-assistant";

afterEach(cleanup);
const wrap = (child: React.ReactNode) => (
  <LanguageProvider initialLocale="pt-BR">{child}</LanguageProvider>
);
describe("fluxos cr�ticos", () => {
  it("atualiza a busca e limpa todos os filtros", () => {
    const onChange = vi.fn();
    render(
      wrap(
        <FilterBar
          filters={{ ...emptyFilters, status: "active" }}
          records={[]}
          onChange={onChange}
        />,
      ),
    );
    fireEvent.change(screen.getByLabelText("Buscar processos"), { target: { value: "obras" } });
    expect(onChange).toHaveBeenCalledWith({ ...emptyFilters, status: "active", search: "obras" });
    fireEvent.click(screen.getByText("Limpar filtros"));
    expect(onChange).toHaveBeenLastCalledWith(emptyFilters);
  });
  it("envia uma consulta r�pida ao assistente e apresenta o resultado", () => {
    Element.prototype.scrollIntoView = vi.fn();
    const onQuery = vi.fn().mockReturnValue({ count: 7, message: "active" });
    render(wrap(<ProcurementAssistant available onQuery={onQuery} />));
    const button = screen.getByRole("button", { name: /ativos/i });
    fireEvent.click(button);
    expect(onQuery).toHaveBeenCalled();
    expect(screen.getByRole("log").textContent).toContain("7");
  });
});
