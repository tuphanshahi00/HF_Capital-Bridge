import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const target = process.env.VITE_DEV_API_TARGET || "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  build: {
    target: "es2020",
    cssCodeSplit: true,
    rollupOptions: {
      output: {
        manualChunks: {
          motion: ["framer-motion"],
          react: ["react", "react-dom"],
          charts: ["recharts"],
        },
      },
    },
  },
  // `npm run serve` serves the optimised build with the same API proxy. Use it (also through ngrok) instead of the dev server:
  // the dev server sends hundreds of unbundled modules, which is very slow over a tunnel.
  preview: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    allowedHosts: [".ngrok-free.dev", ".ngrok-free.app", ".ngrok.io", "localhost", "127.0.0.1"],
    proxy: {
      "/api": { target, changeOrigin: true },
      "/health": { target, changeOrigin: true },
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    // Allows tunnels such as ngrok; set to a list of hosts to restrict in shared environments.
    allowedHosts: [".ngrok-free.dev", ".ngrok-free.app", ".ngrok.io", "localhost", "127.0.0.1"],
    proxy: {
      "/api": { target, changeOrigin: true },
      "/health": { target, changeOrigin: true },
    },
  },
});
