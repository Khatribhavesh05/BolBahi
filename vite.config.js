import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import devApi from './server/devApi.js'
import offline from './server/offline.js'

// Vercel's temporary preview machines run the Vite server under a new host name each time. Vite
// refuses unknown hosts, so that one domain is allowed (and no other).
const allowedHosts = ['.vercel.run']

export default defineConfig({
  server: { allowedHosts },
  preview: { allowedHosts },
  plugins: [react(), tailwindcss(), devApi({ '/api/token': '/api/token.js', '/api/identify-note': '/api/identify-note.js' }), offline()],
})
