// Small, plain rules for the /api forwarder. No Nuxt imports here, so they are easy to test.

// The gateway areas the page may reach. Anything else is 404 and never leaves this server.
const AREAS = new Set(['health', 'auth', 'me', 'account', 'games', 'leaderboard'])
const SEGMENT = /^[A-Za-z0-9_-]{1,64}$/
const LOOPBACK = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1'])

export function allowedPath(path: string): boolean {
  if (!path || path.length > 200) return false
  const parts = path.split('/')
  // Every part must be plain letters, digits, _ or - : no "..", no "%2e", no backslash, no empty part.
  return AREAS.has(parts[0]!) && parts.every((part) => SEGMENT.test(part))
}

// The player's address, for the gateway's rate limits. X-Forwarded-For can be typed by anyone, so it is
// believed only when the request came from Caddy on this same computer.
export function clientIp(socketIp: string | undefined, forwardedFor: string | undefined): string {
  if (socketIp && LOOPBACK.has(socketIp) && forwardedFor) {
    const last = forwardedFor.split(',').pop()!.trim()
    if (last) return last
  }
  return socketIp || 'unknown'
}

// The gateway sets its refresh cookie on /auth. The browser sees the gateway under /api, so the cookie
// must live on /api/auth, or the browser would never send it back to /api/auth/refresh.
export function pageCookie(setCookie: string): string {
  return setCookie.replace(/;\s*Path=\/auth\b/i, '; Path=/api/auth')
}
