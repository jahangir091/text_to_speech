import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

function apiProxy(env: Record<string, string>) {
  const target = env.KOKORO_API_URL || 'http://127.0.0.1:8000'
  const apiKey = env.KOKORO_API_KEY || ''
  return {
    '/api': {
      target,
      changeOrigin: true,
      rewrite: (p: string) => p.replace(/^\/api/, ''),
      configure: (proxy: { on: (event: string, fn: (...args: unknown[]) => void) => void }) => {
        proxy.on('proxyReq', (proxyReq, req) => {
          const headers = req as { headers?: Record<string, string | string[] | undefined> }
          if (apiKey) {
            ;(proxyReq as { setHeader: (k: string, v: string) => void }).setHeader(
              'X-API-Key',
              apiKey,
            )
          }
          const existing = headers.headers?.['x-api-key']
          if (existing && typeof existing === 'string') {
            ;(proxyReq as { setHeader: (k: string, v: string) => void }).setHeader(
              'X-API-Key',
              existing,
            )
          }
        })
      },
    },
  }
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  return {
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: {
        '@': path.resolve(import.meta.dirname, './src'),
      },
    },
    server: {
      host: '127.0.0.1',
      port: 5173,
      proxy: apiProxy(env),
    },
    preview: {
      host: '127.0.0.1',
      port: 4173,
      proxy: apiProxy(env),
    },
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      globals: true,
      exclude: ['**/node_modules/**', '**/e2e/**'],
    },
  }
})