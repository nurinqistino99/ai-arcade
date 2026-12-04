# Security: private traffic (draft)

The goal is that anyone tapping the network between the page and the server cannot read anything important. This
follows section 4.4 of the brief.

## HTTPS with Caddy

- Caddy runs in front of the gateway: `https://localhost:8443`. Plain `http://localhost:8080` only redirects to HTTPS.
  The setup is in [Caddyfile](Caddyfile). Start it with `scripts\start_all.ps1 -Https`.
- **Only `reverse_proxy` is used.** There is no `file_server`, `rewrite`, `php_fastcgi` or `file` matcher, and the admin
  API is off (`admin off`).
- The certificate comes from Caddy's own local authority (`tls internal`). It is for this computer only. No home-made
  encryption is used anywhere.
- Headers added by Caddy:
  - `Strict-Transport-Security` (HSTS, one year): the browser uses HTTPS only for this site.
  - `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: no-referrer`.
  - The `Server` header is removed.

### Which Caddy version, and why

`start_all.ps1 -Https` refuses to start Caddy older than **2.11.9**. I read the advisories listed in the brief
(checked 3 December 2026):

| Published | Severity | Problem | Fixed in | Affects this project? |
|---|---|---|---|---|
| 2026-06-08 | High (CVE-2026-52844) | On Windows, `file_server` could serve blocked files using an encoded backslash | 2.11.4 | Not used here (no `file_server`), but we run on Windows, so it matters if that ever changes |
| 2026-10-13 | Low (CVE-2026-55458) | Hop-by-hop headers leaked through the proxy | 2.11.5 | **Yes**: we use `reverse_proxy` |
| 2026-11-04 | High and medium (five advisories) | `file_server`, `rewrite`, `file` matcher and `php_fastcgi` bypasses; private keys exposed when the data folder fell back to `./caddy` | 2.11.8 | Mostly features we do not use; the key exposure needs `file_server` |

2.11.9 is the first release after all of these fixes, so it is the minimum.

Version installed: TODO (me): paste the output of `tools\caddy.exe version`.

## Cookies, addresses and responses

| Rule | How it is done | Checked by |
|---|---|---|
| Safe cookies | The access and refresh cookies are `HttpOnly`, `Secure` (when served over HTTPS) and `SameSite` (`lax` for access, `strict` for refresh, which is sent only to `/auth`) | `gateway/tests/test_secret_scan.py` |
| Nothing secret in an address | Passwords, tokens and emails travel in the request body. The reset link carries its token after `#`, which the browser never sends to a server. The gateway does not forward query strings to the games | `test_secret_scan.py`, `test_proxy.py` |
| Responses carry only what the page needs | Never returned: a password hash, a password, an email, the JWT or internal secret, a model key, or a stack trace. Game errors become one `{code, message}` shape | `test_secret_scan.py` plays through every route and scans every body and header |
| Game secrets | The culprit and weapon are read only by the judging function. The quiz answer key is removed by code before the panel or the page sees it | mystery `test_case.py` and `test_game.py`; quiz `test_engine.py` and `test_leak_exercise.py` |
| No caching | Every gateway answer has `Cache-Control: no-store` | `test_secret_scan.py` |
| Between services | The games listen on `127.0.0.1` only and refuse any call without the internal secret. If they ever run on another machine, the traffic between the gateway and the game must use TLS too | `test_proxy.py` (direct call gets 403) |

## What TLS cannot hide

A player can always read their **own** traffic in the browser's developer tools. So anything sent to the browser can be
seen by that player. This is why the culprit and the quiz answer key are never sent to the page at all, not even "hidden".

## Proof: a sign-in captured over HTTP and over HTTPS

TODO (me): capture with Wireshark on the loopback interface (Npcap with loopback support).

1. HTTP: sign in at `http://127.0.0.1:8300/docs`. The password is readable in the capture. Screenshot:
   `docs/security/capture_http.png`
2. HTTPS: sign in at `https://localhost:8443/docs`. Only TLS records appear and the password is not readable.
   Screenshot: `docs/security/capture_https.png`

## Dependency checks

TODO (hand-in phase): run `pip-audit` in each service and `npm audit` for the page, and write down what was found and
what I did about it.
