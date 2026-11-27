import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// In development the browser talks to Vite (5173); /api is forwarded to the Python
// server. That keeps everything same-origin, so the session cookie just works.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: { "/api": { target: "http://127.0.0.1:8000" } },
  },
  test: { environment: "jsdom", setupFiles: ["./src/test-setup.ts"], css: false },
});
