import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// Where the API runs during development / `npm run preview` (never used by the production build)
const API = process.env.HRMS_API_PROXY || 'http://127.0.0.1:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    /*
      Installable app (PWA). The service worker caches ONLY the app's own static
      files (HTML shell, JS, CSS, fonts, icons). It never touches /api: every API
      call goes straight to the network, so no personal data, attendance, leave
      or tokens are ever stored in a cache. There is no offline attendance.
    */
    VitePWA({
      registerType: 'prompt',     // a new version waits until the user presses "Refresh"
      injectRegister: false,      // registered in src/pwa/ReloadPrompt.jsx
      manifest: {
        id: '/',
        name: 'Dotsoft HRMS',
        short_name: 'HRMS',
        description: 'Employee attendance and human resource management system.',
        lang: 'en',
        // Relative to the manifest, so the app works on any domain or sub-path
        start_url: '.',
        scope: '.',
        display: 'standalone',
        orientation: 'any',
        theme_color: '#FFFFFF',       // matches the white top bar
        background_color: '#F7F8FB',  // page background (theme.css --soft)
        icons: [
          { src: 'pwa-64x64.png', sizes: '64x64', type: 'image/png' },
          { src: 'pwa-192x192.png', sizes: '192x192', type: 'image/png' },
          { src: 'pwa-512x512.png', sizes: '512x512', type: 'image/png' },
          { src: 'maskable-icon-512x512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        globIgnores: ['dotsoft-logo.png'],  // icon source only
        // Opening any page (e.g. /me/attendance) offline or online serves the app shell...
        navigateFallback: 'index.html',
        // ...but never for API or health URLs
        navigateFallbackDenylist: [/^\/api\//, /^\/health/, /^\/docs/, /^\/openapi\.json/],
        // No runtimeCaching on purpose: requests not in the precache (all /api calls)
        // are not handled by the service worker and go to the network as normal.
        cleanupOutdatedCaches: true,
        clientsClaim: true,
      },
      devOptions: { enabled: false },   // service worker only in the production build
    }),
  ],
  server: {
    // Listen on 127.0.0.1 so http://127.0.0.1:5173 works (by default Vite may
    // only listen on IPv6 "::1", which answers to localhost but not 127.0.0.1)
    host: '127.0.0.1',
    port: 5173,
    // During development, requests to /api/... are forwarded to FastAPI.
    // 127.0.0.1 (not "localhost") avoids a ~2s IPv6 delay on Windows.
    proxy: {
      '/api': API,
    },
  },
  // `npm run preview` serves the production build (with the service worker) on :4173
  preview: {
    host: '127.0.0.1',
    port: 4173,
    proxy: {
      '/api': API,
    },
  },
})
