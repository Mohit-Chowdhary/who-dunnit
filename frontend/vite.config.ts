import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const server = process.env.GAME_SERVER ?? "http://127.0.0.1:8000";
const endpoints = ["/create", "/join", "/leave", "/settings", "/start", "/me", "/health"];

export default defineConfig({
  plugins: [react()],
  server: {
    // Pages and the game server must look like one site, as they do in production. The server
    // refuses requests from other sites, so keep the original address
    proxy: {
      ...Object.fromEntries(
        endpoints.map((path) => [`^${path}$`, { target: server, changeOrigin: false }]),
      ),
      "/ws": { target: server.replace("http", "ws"), ws: true },
    },
  },
  test: { environment: "jsdom", include: ["src/**/*.test.{ts,tsx}"] },
});
