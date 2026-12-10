import { defineConfig } from '@vite-pwa/assets-generator/config'

/*
  App icons for the installable HRMS (PWA), made from the company logo.
  Regenerate after changing the logo:   npm run icons
  Output goes to public/ (committed), so normal builds don't need this tool.

  The logo is wide, so it sits on a white square with padding:
   - "any" icons: small padding
   - maskable (Android shapes) and Apple icons: more padding, so phones that
     crop icons to circles/rounded squares never cut the logo.
  A larger source logo (or SVG) gives sharper icons: replace the image below.
*/
const white = { background: '#FFFFFF', fit: 'contain' }   // contain: never crop the logo

export default defineConfig({
  headLinkOptions: { preset: '2023' },
  preset: {
    transparent: { sizes: [64, 192, 512], favicons: [[48, 'favicon.ico']], padding: 0.08, resizeOptions: white },
    maskable: { sizes: [512], padding: 0.3, resizeOptions: white },
    apple: { sizes: [180], padding: 0.2, resizeOptions: white },
  },
  images: ['public/dotsoft-logo.png'],
})
