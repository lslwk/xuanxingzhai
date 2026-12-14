import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5176,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    license: { fileName: 'licenses.md' },
    rollupOptions: {
      output: {
        manualChunks: {
          chart: ['iztro'],
          ui: ['react', 'react-dom']
        }
      }
    }
  }
})