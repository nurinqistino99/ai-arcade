# Security: private traffic (draft)

The goal is that anyone tapping the network between the page and the server cannot read anything important. This
follows section 4.4 of the brief.

## HTTPS with Caddy

- Caddy runs in front of the website (which talks to the gateway on the server side): `https://localhost:8443`. Plain `http://localhost:8080` only redirects to HTTPS.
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

Version installed (5 December 2026): `v2.11.9 h1:bhZtcRKQOq0fuLvEgCdPYvUxXyGn9kzjG4lh2332DTE=`, from the
GitHub release `caddy_2.11.9_windows_amd64.zip`, whose SHA-512 matched `caddy_2.11.9_checksums.txt`.

## Cookies, addresses and responses

| Rule | How it is done | Checked by |
|---|---|---|
| Safe cookies | The access and refresh cookies are `HttpOnly`, `Secure` (when served over HTTPS) and `SameSite` (`lax` for access, `strict` for refresh, which is sent only to `/auth`) | `gateway/tests/test_secret_scan.py` |
| Nothing secret in an address | Passwords, tokens and emails travel in the request body. The reset link carries its token after `#`, which the browser never sends to a server. The gateway does not forward query strings to the games | `test_secret_scan.py`, `test_proxy.py` |
| Responses carry only what the page needs | Never returned: a password hash, a password, an email, the JWT or internal secret, a model key, or a stack trace. Game errors become one `{code, message}` shape | `test_secret_scan.py` plays through every route and scans every body and header |
| Game secrets | The culprit and weapon are read only by the judging function. The quiz answer key is removed by code before the panel or the page sees it | mystery `test_case.py` and `test_game.py`; quiz `test_engine.py` and `test_leak_exercise.py` |
| No caching | Every gateway answer has `Cache-Control: no-store` | `test_secret_scan.py` |
| Between services | The games listen on `127.0.0.1` only and refuse any call without the internal secret. In Docker they listen only on Docker's own network and publish no port: only the page (3100) can be reached, and Postgres and Redis are on a network with no way out. If they ever run on another machine, the traffic between the gateway and the game must use TLS too | `test_proxy.py` (direct call gets 403), `tests/test_compose.py` |

## What TLS cannot hide

A player can always read their **own** traffic in the browser's developer tools. So anything sent to the browser can be
seen by that player. This is why the culprit and the quiz answer key are never sent to the page at all, not even "hidden".

## Proof: a sign-in captured over HTTP and over HTTPS

Captured on 5 December 2026 with Wireshark 4 on Windows ("Adapter for loopback traffic capture", Npcap), using a
throwaway test account made only for this (the Cookie header was kept folded so no sign-in token shows).

1. **HTTP** (`http://localhost:3100`, filter `tcp.port == 3100 && http.request.method == "POST"`): the
   `POST /api/auth/register` request is plain text. Wireshark decodes the JSON body, and the email, username and
   password are readable in the bytes. Anyone who can watch the network (shared Wi-Fi, a proxy) could read them.

   ![HTTP capture: the password is readable](docs/security/capture_http.png)

2. **HTTPS** (`https://localhost:8443`, Caddy in front of the website, filter `tcp.port == 8443`): the same sign-in
   shows only `TLSv1.2 Application Data` records. The bytes are encrypted: no method, no path, no email, no password.

   ![HTTPS capture: only encrypted TLS records](docs/security/capture_https.png)

So on a real network the arcade must be served over HTTPS (Caddy here, with Secure cookies and HSTS).

## Dependency checks

Run on 5 December 2026. `pip-audit` was installed in a separate virtual environment, so the services' own
environments were not changed.

```powershell
pip-audit --path gateway\.venv\Lib\site-packages      # and the same for mystery, kitchen, quiz
cd web; npm audit
```

| Part | Packages checked | Found | What I did |
|---|---|---|---|
| gateway (Python) | 43 | none | nothing to do |
| mystery (Python) | 80 | none | nothing to do |
| kitchen (Python) | 137 | none | nothing to do |
| quiz (Python) | 108 | none | nothing to do |
| page (`npm audit`) | all of `web/package-lock.json` | 1 high (`tar` ≤ 8.0.1), 9 moderate (`minimatch`, through `archiver` and `readdir-glob`) | Accepted for now, see below |

**Why the npm findings are accepted.** All ten come from Nuxt's **build tools** (`nitropack` → `@vercel/nft` → `tar`,
and `nitropack` → `archiver` → `minimatch`). They run only on the developer's computer while `npm run build` makes the
page, on our own files. None of them is in the page that players use: the built server (`web/.output/server/node_modules`)
contains only `@vue`, `devalue`, `hookable`, `nostics`, `ufo`, `unhead`, `vue` and `vue-bundle-renderer` (checked
inside the Docker image). `npm audit fix` cannot fix them, and the only fix npm offers (`--force`) moves Nuxt back to
4.6.3. I will update Nuxt when a release with fixed versions comes out, and run `npm audit` again before each release.

**Caddy.** The advisories are in the table under "Which Caddy version, and why". `start_all.ps1 -Https` refuses any
Caddy older than 2.11.9.

**Docker images.** The images are built from `python:3.12-slim` and `node:26-slim`. The programs inside run as an
ordinary user, give up every Linux capability (`cap_drop: ALL`) and can never gain new powers
(`no-new-privileges`). Rebuild them (`docker compose build --pull`) to pick up security fixes in the base images.

## The player build

| Rule | How it is done |
|---|---|
| No key, test account or developer data in the installer | `player/build.py` builds from the code only (no tests, no saved games) and refuses to finish if the bundle holds a `.env`, a database or anything that looks like a key. The release workflow builds on a clean GitHub machine and never has a key |
| The player's key stays on their computer | Typed in the first-run pop-up, saved in their own settings file (`%LOCALAPPDATA%\AI Arcade\settings.json`, or `~/.local/share/ai-arcade/settings.json` readable by that user only). The gateway process never gets it; only the games do |
| Only this computer can reach the arcade | Every service listens on `127.0.0.1`. The games still need the internal secret, made at random on the first start |
| Same rules as the developer build | `gateway/player.py` applies the page forwarder's allow-list, drops query strings and keeps the cookie rules; the gateway's documentation pages are not published |

## No key in the history

Checked on 5 December 2026 with `git log -p --all | findstr sk-` (and the same with `grep -oE "sk-[A-Za-z0-9_-]+"` to
list each match). `.env` has never been committed (`git log --all -- .env` is empty). Every `sk-` in the history is
one of these, and none is a real key:

| Match | What it is |
|---|---|
| `sk-test-key-that-must-never-appear`, `sk-abcdefghijklmnop1234`, `sk-not-there-123`, `sk-secret`, `sk-oops` | Fake keys in tests, put there on purpose to prove that responses, logs and the player build hide a key |
| `sk-[A-Za-z0-9_-]...` in `shared/logs.py`, `player/launcher.py`, `player/build.py` | The patterns that find and hide keys |
| `queue-microtask-1.2.3` in `web/package-lock.json` | An npm package name that happens to contain "sk-1" |

The real key lives only in my own `.env` (never committed) and, in the player build, in each player's own settings
file. If a real key were ever committed, it must be revoked at the provider, not only deleted from the history.
