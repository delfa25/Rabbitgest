import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

const apiOrigin = process.env.VITE_API_ORIGIN ? ` ${process.env.VITE_API_ORIGIN}` : "";
const PROD_CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' blob: data:",
  `connect-src 'self'${apiOrigin}`,
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join("; ");

const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
};

function prodCspPlugin(): Plugin {
  return {
    name: "inject-prod-csp",
    apply: "build",
    transformIndexHtml() {
      return [
        {
          tag: "meta",
          attrs: {
            "http-equiv": "Content-Security-Policy",
            content: PROD_CSP,
          },
          injectTo: "head",
        },
      ];
    },
  };
}

// En dev, /api est relayé vers le backend : pas de CORS à gérer, même origine.
export default defineConfig({
  plugins: [react(), prodCspPlugin()],
  server: {
    headers: SECURITY_HEADERS,
    proxy: { "/api": { target: process.env.VITE_API_PROXY ?? "http://localhost:8000", changeOrigin: true } },
  },
  preview: {
    headers: {
      ...SECURITY_HEADERS,
      "Content-Security-Policy": `${PROD_CSP}; frame-ancestors 'none'`,
    },
  },
});
