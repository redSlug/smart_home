import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { FLASK_PORT, FLASK_HOST } from './config.js'

const BACKEND_URL = `http://${FLASK_HOST}:${FLASK_PORT}`

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/devices': BACKEND_URL,
      '/toggle': BACKEND_URL,
      '/refresh': BACKEND_URL,
    },
  },
  build: {
    outDir: '../static',
    emptyOutDir: true,
  },
})
