import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import devApi from './server/devApi.js'
import offline from './server/offline.js'

export default defineConfig({
  plugins: [react(), tailwindcss(), devApi({ '/api/token': '/api/token.js', '/api/identify-note': '/api/identify-note.js' }), offline()],
})
