import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The frontend talks to the FastAPI backend through the /api proxy so the
// browser only ever needs to reach the Vite dev server.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
});
