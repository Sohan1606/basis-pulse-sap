import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev server proxies API calls to the local backend (docker compose or uvicorn).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/metrics": "http://localhost:8000",
    },
  },
  build: { outDir: "dist", sourcemap: false },
});
