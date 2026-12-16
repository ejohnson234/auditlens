import { defineConfig, loadEnv } from "vite";
export default defineConfig({
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    allowedHosts: [
      ".oaiusercontent.com",
      loadEnv("development", ".", "AUDITLENS_").AUDITLENS_HOST || "localhost",
    ],
    fs: { allow: ["."] },
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
