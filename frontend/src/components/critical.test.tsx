// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n";
import { FilterBar } from "./procurement-filters";
import { emptyFilters } from "@/lib/procurement";
import { ProcurementAssistant } from "./procurement-assistant";
import { ProcurementTable } from "./procurement-table";
import { LiveAssistant } from "./live-assistant";
import { mapRecord } from "@/lib/procurement-api";
import * as chat from "@/lib/chat";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});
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
    const button = screen.getByRole("button", { name: "Quais processos estão ativos?" });
    fireEvent.click(button);
    expect(onQuery).toHaveBeenCalled();
    expect(screen.getByRole("log").textContent).toContain("7");
  });
  it("exibe os campos adicionais e mantém os dias de inatividade vindos da API", () => {
    const record = mapRecord({
      numero_processo: "123/2026",
      modalidade: "Pregão",
      objeto: "Materiais",
      demandante: "Unidade A",
      tipo: "BENS",
      valor_estimado: 10000,
      valor_final: null,
      situacao: "PESQUISA DE PREÇOS",
      grupo_situacao: "EM_ANDAMENTO",
      ativo: true,
      setor_atual: "CCL",
      data_abertura: "2026-01-01",
      data_publicacao: null,
      data_entrada_etapa: "2026-02-01",
      data_ultima_movimentacao: "2026-03-01",
      data_encerramento: null,
      dias_em_aberto: 334,
      dias_sem_movimentacao: 275,
      em_alerta: true,
      dias_tramitacao: null,
      natureza_dados: "SINTÉTICO",
    });
    render(wrap(<ProcurementTable records={[record]} />));
    expect(screen.getByRole("columnheader", { name: "Setor atual" })).toBeTruthy();
    expect(screen.getByRole("columnheader", { name: "Valor final" })).toBeTruthy();
    expect(screen.getByRole("cell", { name: "275 dias" })).toBeTruthy();
    expect(screen.getByRole("cell", { name: "CCL" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "123/2026" }));
    expect(screen.getByText("334 dias")).toBeTruthy();
  });
  it("envia as duas novas sugestões à API com a pergunta completa", async () => {
    Element.prototype.scrollIntoView = vi.fn();
    const ask = vi.spyOn(chat, "askAssistant").mockResolvedValue({
      status: "ok",
      resposta: "Consulta realizada",
      tabela: null,
      auditoria: null,
    });
    render(wrap(<LiveAssistant full />));
    const questions = [
      "Quais os 5 processos ativos há mais tempo sem movimentação?",
      "Quais os 5 processos homologados com maior valor final registrado?",
    ];
    for (const question of questions) {
      const button = screen.getByRole("button", { name: question });
      fireEvent.click(button);
      expect(ask).toHaveBeenLastCalledWith(question, expect.any(AbortSignal));
      await waitFor(() => expect(button.hasAttribute("disabled")).toBe(false));
    }
  });
});
