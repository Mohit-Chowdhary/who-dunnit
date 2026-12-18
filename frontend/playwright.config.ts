import { defineConfig } from "@playwright/test";
import { resolve } from "node:path";

// Its own ports, so it can run beside the servers you use yourself
const GAME_PORT = 8011;
const SANDBOX = "http://127.0.0.1:8111";
const SITE = "http://localhost:5183";
const python = resolve(
  process.platform === "win32" ? "..\\.venv\\Scripts\\python" : "../.venv/bin/python",
);

export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 240_000,
  use: { baseURL: SITE, channel: "chrome", viewport: { width: 1366, height: 650 } },
  webServer: [
    {
      // Runs the players' code. Docker must be running
      command: `${python} -m sandbox.run --port 8111`,
      cwd: "..",
      url: `${SANDBOX}/health`,
      timeout: 300_000,
    },
    {
      // Lets the host pick very short timers, so a whole match takes a few minutes
      command: `${python} e2e/quick_server.py --port ${GAME_PORT}`,
      url: `http://127.0.0.1:${GAME_PORT}/health`,
      env: { SANDBOX_URL: SANDBOX },
    },
    {
      // The finished build, because Vite only allows one development server per project
      command: "npx vite build && npx vite preview --port 5183 --strictPort",
      url: SITE,
      env: { GAME_SERVER: `http://127.0.0.1:${GAME_PORT}` },
    },
  ],
});
