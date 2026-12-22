import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: "http://localhost:3198", locale: "pt-BR" },
  webServer: {
    command: "npm run dev -- --port 3198",
    url: "http://localhost:3198",
    reuseExistingServer: false,
    env: { NEXT_PUBLIC_DEMO_MODE: "true" },
    timeout: 120000,
  },
});
