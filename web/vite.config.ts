import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// base './' so the built site works from any sub-path (GitHub Pages, Netlify, a folder).
// The 3D scenes are lazy-loaded (React.lazy), so three.js lands in its own chunk and the
// landing page stays light.
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { chunkSizeWarningLimit: 1200 },
})
