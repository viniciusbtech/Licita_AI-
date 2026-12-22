import { test, expect } from "@playwright/test";

test("login e importação", async ({ page }) => {
  await page.goto("/admin/login");
  await page.getByLabel("E-mail").fill("admin@demo.local");
  await page.getByLabel("Senha", { exact: true }).fill("LicitaDemo123");
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page).toHaveURL(/admin\/importacao/);
  await page
    .locator("input[type=file]")
    .setInputFiles({
      name: "teste.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(
        "modalidade,numero_processo,objeto,demandante,tipo,data_abertura,situacao,setor_atual\nPregão,123,Material,Unidade,Bens,2025-01-01,Ativo,Compras\n",
      ),
    });
  await page.getByRole("button", { name: "Importar agora" }).click();
  await expect(page.getByText("Resultado da carga")).toBeVisible();
});
test("filtros e chat", async ({ page }) => {
  await page.goto("/processos");
  const search = page.getByLabel("Buscar processos");
  await search.fill("consulta-inexistente-xyz");
  await expect(search).toHaveValue("consulta-inexistente-xyz");
  await page.getByRole("button", { name: "Limpar filtros" }).click();
  await expect(search).toHaveValue("");
  await page.goto("/assistente");
  const question = page.getByLabel("Escreva sua pergunta…");
  await question.fill("Pergunta de teste");
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByRole("log")).toContainText("Pergunta de teste");
});
