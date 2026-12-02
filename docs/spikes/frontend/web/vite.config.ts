import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: { assetsInlineLimit: 0 }, // no data: URIs / inline assets, keeps CSP strict
  test: { environment: "jsdom", setupFiles: ["./src/setup.ts"], globals: true },
});
