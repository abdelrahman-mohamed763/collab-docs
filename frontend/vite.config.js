import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // In dev, the React app runs on :5173 and forwards API calls to FastAPI on :8000.
    proxy: { "/api": "http://localhost:8000" },
  },
});
