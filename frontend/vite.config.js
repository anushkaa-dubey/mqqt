import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Proxy API calls to FastAPI backend so we avoid CORS issues in development
    proxy: {
      '/sites': 'http://localhost:8000',
      '/modules': 'http://localhost:8000',
      '/module': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
    },
  },
})
