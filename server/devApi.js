// Serves the api/ functions during `npm run dev`, so no Vercel account is needed locally.
import { loadEnv } from 'vite'
import handle from './handle.js'

export default function devApi(routes) {
  return {
    name: 'dev-api',
    apply: 'serve',
    configureServer(server) {
      // Server-side variables only: nothing here reaches the browser bundle.
      const env = loadEnv(server.config.mode, server.config.root, '')
      for (const [key, value] of Object.entries(env)) process.env[key] ??= value

      for (const [path, file] of Object.entries(routes)) {
        server.middlewares.use(path, async (req, res) => {
          try {
            await handle(req, res, async () => (await server.ssrLoadModule(file)).default)
          } catch (error) {
            server.config.logger.error(`${path}: ${error.message}`)
            if (!res.writableEnded) res.status(500).json({ error: 'Server error' })
          }
        })
      }
    },
  }
}
