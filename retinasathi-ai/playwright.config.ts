import { defineConfig } from "@playwright/test";
import { randomUUID } from "node:crypto";
process.env.E2E_PASSWORD ??= randomUUID();
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 45000,
  use: { baseURL: "http://127.0.0.1:14219", reducedMotion: "reduce" },
  webServer: [
    {
      command:
        "cd ../backend && PYTHONPATH=. .venv/bin/python tests/web_server.py",
      url: "http://127.0.0.1:18219/health",
    },
    {
      command:
        "API_PROXY=http://127.0.0.1:18219 npm run start -- --host 127.0.0.1 --port 14219 --strictPort --bypass-lock",
      url: "http://127.0.0.1:14219",
    },
  ],
});
