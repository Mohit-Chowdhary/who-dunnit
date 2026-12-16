import { defineConfig } from "@playwright/test";

// Its own ports, so it can run beside the servers you use yourself
const GAME_PORT = 8011;
const SITE = "http://localhost:5183";
const python = process.platform === "win32" ? "..\\.venv\\Scripts\\python" : "../.venv/bin/python";

export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 60_000,
  use: { baseURL: SITE, channel: "chrome", viewport: { width: 1366, height: 650 } },
  webServer: [
    {
      command: `${python} ../backend/run.py --port ${GAME_PORT}`,
      url: `http://127.0.0.1:${GAME_PORT}/health`,
    },
    {
      // The finished build, because Vite only allows one development server per project
      command: "npx vite build && npx vite preview --port 5183 --strictPort",
      url: SITE,
      env: { GAME_SERVER: `http://127.0.0.1:${GAME_PORT}` },
    },
  ],
});
