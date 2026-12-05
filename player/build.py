"""Builds the player bundle for this computer's system (Windows or Linux) in dist/AI Arcade.

    python player/build.py --python <folder of a portable Python 3.12> [--version 1.0.0]

The portable Python is a "python-build-standalone" build (made to be moved to another folder). GitHub Actions gets
it with `uv python install 3.12` (see .github/workflows/release.yml). The bundle holds:
    runtime/            that Python
    libs/<service>/     each service's libraries, kept apart like the four .venv folders
    app/<service>/      the code of gateway, mystery, kitchen, quiz (no tests, no saved games), shared/, harness/
    app/web/            the page, built once with `nuxt generate` (no Node.js needed to play)
    app/player/         launcher.py and defaults.env (the model choice and prices; never a key)
The installer scripts (player/windows, player/linux) then wrap this folder. Uses Python's own library only.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAYER = ROOT / "player"
SERVICES = ["gateway", "mystery", "kitchen", "quiz"]
SKIP = shutil.ignore_patterns("tests", "__pycache__", ".pytest_cache", ".venv", "saves", "*.db", "*.sqlite", "*.log",
                              ".env", ".env.*", "pytest.ini", "Dockerfile")
# The settings a release may fix ahead of time: the model choice, prices and the mail server. From the build's
# environment (GitHub repository variables), never from a .env file, and never a key or password.
DEFAULT_NAMES = re.compile(r"^(LLM_PROVIDER|LLM_MODEL|LLM_BASE_URL|LLM_REASONING_EFFORT|MODEL_\w+|PROVIDER_\w+|"
                           r"BASE_URL_\w+|PRICE_\w+|SMTP_HOST|SMTP_PORT)$")
PRIVATE = re.compile(r"KEY|PASSWORD|SECRET|TOKEN", re.IGNORECASE)
SECRET_TEXT = re.compile(rb"sk-[A-Za-z0-9_-]{20,}")
BLANK_TEMPLATES = {".env.example", ".env.sample", ".env.template"}  # setting names without values: fine to ship
TEXT_FILES = {".py", ".json", ".md", ".txt", ".env", ".toml", ".yml", ".yaml", ".html", ".js", ".ts", ".css"}


def defaults_text(environ):
    lines = ["# Model choice, prices and mail server for this release (player/build.py). Never a key or password."]
    for name in sorted(environ):
        value = environ[name].strip()
        if DEFAULT_NAMES.match(name) and not PRIVATE.search(name) and value:
            lines.append(f"{name}={value}")
    return "\n".join(lines) + "\n"


def problems(folder):
    """What must never ship: a .env file, a database, or a key in our own code (brief 10: no key, no test accounts,
    no developer data). The libraries are checked for files only; our code (app/) is also read for keys."""
    found = []
    for path in Path(folder).rglob("*"):
        if not path.is_file():
            continue
        name = path.name.lower()
        if name == ".env" or (name.startswith(".env.") and name not in BLANK_TEMPLATES):
            found.append(f"settings file: {path}")
        elif path.suffix.lower() in {".db", ".sqlite", ".sqlite3"}:
            found.append(f"database: {path}")
        elif "app" in path.relative_to(folder).parts[:1] and path.suffix.lower() in TEXT_FILES \
                and path.stat().st_size < 5_000_000 and SECRET_TEXT.search(path.read_bytes()):
            found.append(f"looks like a key: {path}")
    return found


def run(command, **options):
    print("  $", " ".join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], check=True, **options)


def precompile(python, folders):
    """Compile ahead only to make the first start faster: never a reason to stop the build. Folders named
    "templates" are skipped: libraries keep fill-in-the-blank files there (CrewAI's "class {{crew_name}}():")
    that are not Python and are never run. Returns True when everything else compiled."""
    result = subprocess.run([str(python), "-m", "compileall", "-q", "-j", "0", "-x", r"[/\\]templates[/\\]",
                             *[str(folder) for folder in folders]])
    return result.returncode == 0


def install_libraries(python, service, libs, work):
    """pip install the service's requirements.txt into its own folder, without the test tools."""
    wanted = [line for line in (ROOT / service / "requirements.txt").read_text(encoding="utf-8").splitlines()
              if line.strip() and not line.strip().startswith(("#", "pytest"))]
    requirements = work / f"{service}-requirements.txt"
    requirements.write_text("\n".join(wanted) + "\n", encoding="utf-8")
    run([python, "-m", "pip", "install", "--disable-pip-version-check", "--no-warn-script-location",
         "--quiet", "--target", libs / service, "-r", requirements])


def build_page(target):
    npm = "npm.cmd" if os.name == "nt" else "npm"
    web = ROOT / "web"
    # Only when the packages are missing (a fresh GitHub machine). "npm ci" first deletes node_modules, which fails
    # half-way on Windows while the developer's own page server is running and holds some of its files.
    if not (web / "node_modules").exists():
        run([npm, "ci"], cwd=web)
    run([npm, "exec", "--", "nuxt", "generate"], cwd=web)
    shutil.copytree(web / ".output" / "public", target)


def build(python_home, out, version, page=True, page_only=False):
    out = Path(out)
    sys.path.insert(0, str(PLAYER))
    from launcher import DEFAULTS_FILE, Layout
    layout = Layout(out)
    if page_only:  # the Python part is already built: add the page and finish
        print(f"Adding the page to {out}")
        shutil.rmtree(layout.app / "web", ignore_errors=True)
        build_page(layout.app / "web")
        finish(out, layout, version)
        return
    if out.exists():
        shutil.rmtree(out)
    work = out.parent / "build-work"
    work.mkdir(parents=True, exist_ok=True)
    print(f"Building {out} (version {version})")
    shutil.copytree(python_home, out / "runtime", ignore=shutil.ignore_patterns("__pycache__"))
    for service in SERVICES:
        print(f"- libraries for {service}")
        install_libraries(layout.python, service, layout.libs, work)
        shutil.copytree(ROOT / service, layout.app / service, ignore=SKIP)
    for folder in ("shared", "harness"):
        shutil.copytree(ROOT / folder, layout.app / folder, ignore=SKIP)
    (layout.app / "player").mkdir(parents=True)
    shutil.copy2(PLAYER / "launcher.py", layout.app / "player" / "launcher.py")
    (layout.app / "player" / DEFAULTS_FILE).write_text(defaults_text(os.environ), encoding="utf-8")
    if page:
        print("- the page")
        build_page(layout.app / "web")
    shutil.rmtree(work, ignore_errors=True)
    finish(out, layout, version)


def finish(out, layout, version):
    (out / "VERSION").write_text(version + "\n", encoding="utf-8")
    print("- compiling, so the first start is faster")
    if not precompile(layout.python, [layout.app, layout.libs]):
        print("  (some files were not compiled ahead; Python compiles them when they are first used)")
    found = problems(out)
    if found:
        raise SystemExit("Refusing to ship this bundle:\n  " + "\n  ".join(found))
    print(f"Done: {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--python", required=True, help="the folder of a portable (python-build-standalone) Python")
    parser.add_argument("--out", default=str(ROOT / "dist" / "AI Arcade"))
    parser.add_argument("--version", default="0.0.0")
    parser.add_argument("--no-page", action="store_true", help="skip the page (for a quick test of the Python part)")
    parser.add_argument("--page-only", action="store_true", help="add the page to a bundle that is already built")
    args = parser.parse_args()
    build(Path(args.python), Path(args.out), args.version.lstrip("v"), page=not args.no_page,
          page_only=args.page_only)


if __name__ == "__main__":
    main()
