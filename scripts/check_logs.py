"""Follow one click through the log files, and check that no secret is in them (Stage 11, Done when).

    gateway\\.venv\\Scripts\\python.exe scripts\\check_logs.py --recent      (my last clicks and their request IDs)
    gateway\\.venv\\Scripts\\python.exe scripts\\check_logs.py --request req_... --password "the test password"

It prints every line of that request ID from every service, then says "found" or "not found" for each secret:
the test password you typed, and the model key, internal secret and JWT secret from .env. It never prints a secret.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET_SETTINGS = {"the model key (LLM_API_KEY)": "LLM_API_KEY", "the internal secret": "INTERNAL_SECRET",
                   "the JWT secret": "JWT_SECRET"}


def lines(folder):
    for path in sorted(Path(folder).glob("*.log*")):
        for text in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if text.startswith("{"):
                yield text


def follow(folder, request_id):
    """Every log line of one click, in the order of the files (gateway, kitchen, mystery, quiz) and of time."""
    found = []
    for text in lines(folder):
        line = json.loads(text)
        if line.get("request_id") == request_id:
            found.append(line)
    return found


def recent(folder, count=10):
    """The last clicks the gateway answered, so I can pick a request ID to follow."""
    path = Path(folder) / "gateway.log"
    if not path.exists():
        return []
    clicks = [json.loads(text) for text in path.read_text(encoding="utf-8", errors="replace").splitlines()
              if text.startswith("{")]
    return [line for line in clicks if line.get("event", "").startswith("request")][-count:]


def scan(folder, secrets):
    """For each named secret: is it anywhere in the log files? (True = found.) Empty secrets are skipped."""
    everything = "\n".join(lines(folder))
    return {name: value in everything for name, value in secrets.items() if value}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--folder", default=str(ROOT / "logs"))
    parser.add_argument("--request", help="a request ID, from the X-Request-ID header or a log line")
    parser.add_argument("--password", help="the test password you signed in with")
    parser.add_argument("--recent", action="store_true", help="list the last clicks at the gateway")
    args = parser.parse_args()
    if args.recent:
        for line in recent(args.folder):
            print(f"  {line.get('time', '')}  {line.get('request_id')}  {line.get('method', '')} "
                  f"{line.get('path', '')} -> {line.get('status')}")
    if args.request:
        found = follow(args.folder, args.request)
        print(f"{len(found)} lines for {args.request}:")
        for line in found:
            extra = {k: v for k, v in line.items() if k not in ("time", "service", "level", "event", "request_id")}
            print(f"  {line.get('time', '')}  {line.get('service', '?'):8} {line.get('level', ''):7} "
                  f"{line.get('event', '')}  {json.dumps(extra, ensure_ascii=False)[:160]}")
    try:
        sys.path.insert(0, str(ROOT / "shared"))
        import arcade  # noqa: F401  (loads .env, so the secrets can be compared without being shown)
    except ImportError:
        pass
    secrets = {name: os.environ.get(setting, "") for name, setting in SECRET_SETTINGS.items()}
    if args.password:
        secrets["the test password"] = args.password
    leaks = scan(args.folder, secrets)
    for name, found in leaks.items():
        print(f"{name}: {'FOUND IN THE LOGS' if found else 'not found'}")
    return 1 if any(leaks.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
