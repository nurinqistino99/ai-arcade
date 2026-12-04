import { describe, expect, it } from 'vitest'
import { allowedPath, clientIp, pageCookie } from '../server/utils/forwarding'

describe('allowedPath: only gateway areas the page needs can be reached', () => {
  it.each([
    'health', 'health/games', 'auth/login', 'auth/register', 'me', 'account/password',
    'games/mystery/games', 'games/quiz/games/abc123/answer', 'leaderboard/kitchen',
  ])('allows %s', (path) => expect(allowedPath(path)).toBe(true))

  it.each([
    '', 'docs', 'openapi.json', 'admin', 'games/../me', 'games/./x', 'auth/%2e%2e/x',
    'games\mystery', 'games//mystery', 'games/mystery games', 'x'.repeat(300),
  ])('refuses %s', (path) => expect(allowedPath(path)).toBe(false))
})

describe('clientIp: the gateway rate-limits by the real player address', () => {
  it('uses the socket address when the page is reached directly', () => {
    expect(clientIp('203.0.113.5', undefined)).toBe('203.0.113.5')
  })
  it('ignores X-Forwarded-For from a stranger (it could be faked)', () => {
    expect(clientIp('203.0.113.5', '1.2.3.4')).toBe('203.0.113.5')
  })
  it('believes X-Forwarded-For only from Caddy on this computer, last entry', () => {
    expect(clientIp('127.0.0.1', '9.9.9.9, 198.51.100.7')).toBe('198.51.100.7')
    expect(clientIp('::1', '198.51.100.7')).toBe('198.51.100.7')
  })
  it('falls back to a fixed word when nothing is known', () => {
    expect(clientIp(undefined, undefined)).toBe('unknown')
  })
})

describe('pageCookie: the gateway cookie paths are moved under /api', () => {
  it('moves the refresh cookie from /auth to /api/auth', () => {
    expect(pageCookie('arcade_refresh=abc; Path=/auth; HttpOnly; SameSite=strict'))
      .toBe('arcade_refresh=abc; Path=/api/auth; HttpOnly; SameSite=strict')
  })
  it('leaves the access cookie on / alone', () => {
    const cookie = 'arcade_access=xyz; HttpOnly; Path=/; SameSite=lax'
    expect(pageCookie(cookie)).toBe(cookie)
  })
})
