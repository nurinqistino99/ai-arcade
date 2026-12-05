import tailwindcss from '@tailwindcss/vite'

export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  devtools: { enabled: false },
  // Runs in the browser only: every screen needs the player's sign-in cookie, which the /api forwarder passes on.
  ssr: false,
  // The fonts come from npm packages and ship inside the built page (no font website at play time).
  css: [
    '@fontsource/inter/400.css', '@fontsource/inter/600.css', '@fontsource/inter/700.css',
    '@fontsource/baloo-2/700.css', '@fontsource/baloo-2/800.css',
    '~/assets/css/main.css',
  ],
  vite: { plugins: [tailwindcss()] },
  runtimeConfig: {
    // Server-only: where the gateway is. Set NUXT_GATEWAY_URL to change it. Never sent to the browser.
    gatewayUrl: 'http://127.0.0.1:8300',
  },
  app: {
    // A short fade between pages (stopped by the Motion setting and "reduce motion", see main.css).
    pageTransition: { name: 'page', mode: 'out-in' },
    head: {
      title: 'AI Arcade',
      htmlAttrs: { lang: 'en' },
      meta: [{ name: 'viewport', content: 'width=device-width, initial-scale=1' }],
    },
  },
  routeRules: {
    // Pages show personal data, so no browser or proxy keeps a copy.
    '/**': { headers: { 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'x-frame-options': 'DENY' } },
  },
})
