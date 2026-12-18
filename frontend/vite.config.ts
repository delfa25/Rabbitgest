import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// En dev, /api est relayé vers le backend : pas de CORS à gérer, même origine.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": { target: process.env.VITE_API_PROXY ?? "http://localhost:8000", changeOrigin: true } },
  },
});
