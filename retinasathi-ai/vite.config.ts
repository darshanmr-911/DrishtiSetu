import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";
const proxy = {
  "/api": process.env.API_PROXY || "http://127.0.0.1:8000",
  "/health": process.env.API_PROXY || "http://127.0.0.1:8000",
};
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      manifest: {
        name: "DrishtiSetu",
        short_name: "DrishtiSetu",
        theme_color: "#08675e",
        display: "browser",
      },
      workbox: {
        globPatterns: ["**/*.{js,css,html,svg,woff2}"],
        navigateFallbackDenylist: [/^\/api\//, /^\/health/],
        maximumFileSizeToCacheInBytes: 4000000,
      },
    }),
  ],
  server: { proxy },
  preview: { proxy },
});
