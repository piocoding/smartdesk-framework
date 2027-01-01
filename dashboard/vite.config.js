import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// During development, requests to /api go to the nginx gateway on port 8000.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
