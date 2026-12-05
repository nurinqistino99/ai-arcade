"""AI Arcade launcher: the player build's only program the player opens (brief 10, player build).

It runs with the Python inside the installation, and uses Python's own library only (tkinter for the window).
1. The first time, a pop-up asks for the model key (with a Test key button), and optionally an email and app password
   for "Forgot password". They are saved only in the player's own settings file (data_dir()), never in the program.
2. It starts the gateway (which also serves the page) and the three games on 127.0.0.1, waits until they answer,
   and opens the browser.
3. Closing the window stops every game.
The player's data (accounts, saved games, settings) is in data_dir(), outside the installation, so an update keeps it.

For tests and the release check:  launcher.py --no-window --practice --data <folder> --stop-file <file>
"""
import argparse
import json
import os
import platform
import re
import secrets
import site
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = "AI Arcade"
SETTINGS_FILE = "settings.json"
DEFAULTS_FILE = "defaults.env"  # the model choice and prices, written by player/build.py; never a key
PAGE_PORT = 3100
GAMES = ["mystery", "kitchen", "quiz"]
SERVICES = GAMES + ["gateway"]
READY_SECONDS = 240  # the first start after installing is the slowest (CrewAI takes a while to load)
# Settings names that are never taken from defaults.env: a key or password belongs to the player only.
PRIVATE = re.compile(r"KEY|PASSWORD|SECRET|TOKEN", re.IGNORECASE)
MODEL_SETTINGS = re.compile(r"^(LLM_|MODEL_|PROVIDER_|BASE_URL_|PRICE_)")
# The only parts of the computer's own environment passed on: what Python and the operating system need.
# Anything else (a developer's LLM_API_KEY, DATABASE_URL, PYTHONPATH...) could change the arcade, so it is left out.
COMPUTER = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "HOME", "USERPROFILE",
            "LOCALAPPDATA", "APPDATA", "PROGRAMDATA", "USERNAME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TZ",
            "DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME",
            "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR"}


class Layout:
    """Where things are inside the installation (made by player/build.py)."""

    def __init__(self, root):
        self.root = Path(root)
        self.app = self.root / "app"          # the services' code, shared/, harness/, web/ (the built page), player/
        self.libs = self.root / "libs"        # one folder of libraries per service, like the four .venv folders
        self.runtime = self.root / "runtime"  # the Python that came with the installer
        windows = (self.runtime / "python.exe").exists() or os.name == "nt"
        self.python = self.runtime / "python.exe" if windows else self.runtime / "bin" / "python3"


# --- the player's own folder and settings ---

def data_dir(system=None, environ=None, home=None):
    system = system or platform.system()
    environ = os.environ if environ is None else environ
    home = Path.home() if home is None else Path(home)
    if system == "Windows":
        return Path(environ.get("LOCALAPPDATA") or home / "AppData" / "Local") / APP_NAME
    if system == "Darwin":
        return home / "Library" / "Application Support" / APP_NAME
    return Path(environ.get("XDG_DATA_HOME") or home / ".local" / "share") / "ai-arcade"


def load_settings(folder):
    try:
        return json.loads((Path(folder) / SETTINGS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(folder, settings):
    """Written so only this user can read it (on Linux), then swapped in at once, so a crash never half-writes it."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    temporary = folder / (SETTINGS_FILE + ".new")
    handle = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2)
    os.replace(temporary, folder / SETTINGS_FILE)


def ensure_secrets(settings):
    """The internal secret and the sign-in (JWT) secret are made on the first start and then kept,
    so an update does not sign every player out. Returns True when something new was made."""
    made = False
    for name in ("INTERNAL_SECRET", "JWT_SECRET"):
        if not settings.get(name):
            settings[name] = secrets.token_hex(32)
            made = True
    return made


def read_defaults(path):
    """KEY=VALUE lines from defaults.env, without any key, password or secret."""
    values = {}
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = (part.strip() for part in line.split("=", 1))
        if name and not PRIVATE.search(name):
            values[name] = value.strip('"').strip("'")
    return values


def needs_setup(settings, defaults):
    if defaults.get("LLM_PROVIDER", "").lower() == "fake":
        return False
    return not settings.get("LLM_API_KEY", "").strip()


# --- what each service is told ---

def service_env(service, layout, data, settings, defaults, ports, computer, practice=False):
    data = Path(data)
    env = {name: value for name, value in computer.items() if name.upper() in COMPUTER}
    paths = [layout.app / service, layout.libs / service, layout.app / "shared", layout.app / "harness"]
    env.update({
        "PYTHONPATH": os.pathsep.join(str(path) for path in paths),
        "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
        "ARCADE_NO_DOTENV": "1",  # every setting comes from here, never from a .env file
        "SERVICE_NAME": service,
        "LOG_DIR": str(data / "logs"), "LOG_KEEP_DAYS": "7",
        "PHOENIX_COLLECTOR_ENDPOINT": "",
        "INTERNAL_SECRET": settings.get("INTERNAL_SECRET", ""),
    })
    if service == "gateway":
        email = settings.get("SMTP_USER", "").strip()
        mail_on = bool(email and settings.get("SMTP_PASSWORD") and defaults.get("SMTP_HOST"))
        env.update({
            "DATABASE_URL": "sqlite:///" + (data / "arcade.db").as_posix(),
            "REDIS_URL": "memory://",  # one program, so the rate limits are kept in its memory
            "JWT_SECRET": settings.get("JWT_SECRET", ""),
            "COOKIE_SECURE": "false",  # plain http://127.0.0.1: a Secure cookie would never come back
            "TRUSTED_PROXIES": "",     # the browser talks to the gateway directly
            "SITE_URL": f"http://127.0.0.1:{ports['page']}",
            "WEB_DIR": str(layout.app / "web"),
            "PASSWORD_RESET": "on" if mail_on else "off",
            **{f"{game.upper()}_URL": f"http://127.0.0.1:{ports[game]}" for game in GAMES},
        })
        if mail_on:
            env.update({"SMTP_HOST": defaults["SMTP_HOST"], "SMTP_PORT": defaults.get("SMTP_PORT", "587"),
                        "SMTP_USER": email, "SMTP_PASSWORD": settings["SMTP_PASSWORD"],
                        "MAIL_FROM": f"{APP_NAME} <{email}>"})
        return env  # the gateway never calls the model, so it never gets the key
    env.update({name: value for name, value in defaults.items() if MODEL_SETTINGS.match(name)})
    env["LLM_API_KEY"] = settings.get("LLM_API_KEY", "")
    if practice:
        for name in [name for name in env if name.startswith(("MODEL_", "PROVIDER_"))]:
            del env[name]
        env.update({"LLM_PROVIDER": "fake", "LLM_MODEL": "fake", "LLM_API_KEY": ""})
    if service == "mystery":
        env["MYSTERY_DB"] = str(data / "mystery.db")
    return env


def free_port(preferred=None):
    """The preferred port if nothing uses it, otherwise any free port on 127.0.0.1."""
    if preferred:
        with socket.socket() as probe:
            probe.settimeout(0.3)
            in_use = probe.connect_ex(("127.0.0.1", preferred)) == 0
        if not in_use:
            try:
                with socket.socket() as trial:
                    trial.bind(("127.0.0.1", preferred))
                    return preferred
            except OSError:
                pass
    with socket.socket() as trial:
        trial.bind(("127.0.0.1", 0))
        return trial.getsockname()[1]


def command(service, layout, port):
    """Each service runs through this file (--serve), so its libraries folder becomes a site folder first."""
    return [str(layout.python), str(layout.app / "player" / "launcher.py"), "--serve", service, "--port", str(port)]


def serve(service, port, layout):
    """Runs inside the service's own process. site.addsitedir also reads the libraries' .pth files, which
    PYTHONPATH alone does not (pywin32, used by CrewAI on Windows, needs them, as in a .venv)."""
    site.addsitedir(str(layout.libs / service))
    os.chdir(layout.app / service)
    import uvicorn
    uvicorn.run("player:app" if service == "gateway" else "main:app", host="127.0.0.1", port=port,
                access_log=False)


def check_key(layout):
    """Runs inside a test process with the mystery service's settings: one tiny real model call."""
    site.addsitedir(str(layout.libs / "mystery"))
    import arcade
    arcade.langchain_model("mystery", timeout=20).invoke("Reply with the single word OK.")
    print("KEY-OK")


def hide_key(text, settings):
    for name in ("LLM_API_KEY", "SMTP_PASSWORD"):
        if settings.get(name):
            text = text.replace(settings[name], "[hidden]")
    return re.sub(r"sk-[A-Za-z0-9_-]{6,}", "[hidden]", text)


NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def test_key(layout, data, settings, defaults):
    """One tiny real call with the key in the pop-up. Returns (worked, message for the player)."""
    env = service_env("mystery", layout, data, settings, defaults,
                      {"page": PAGE_PORT, **{game: 0 for game in GAMES}}, dict(os.environ))
    try:
        result = subprocess.run([str(layout.python), str(layout.app / "player" / "launcher.py"), "--check-key"],
                                cwd=layout.app / "mystery", env=env,
                                capture_output=True, text=True, timeout=45, creationflags=NO_WINDOW)
    except subprocess.TimeoutExpired:
        return False, "No answer from the model service in 45 seconds. Check your internet connection."
    if "KEY-OK" in result.stdout:
        return True, "The key works."
    lines = [line for line in result.stderr.strip().splitlines() if line.strip()]
    reason = hide_key(lines[-1] if lines else "unknown problem", settings)
    return False, "The key did not work: " + reason[:200]


# --- running the arcade ---

class Arcade:
    def __init__(self, layout, data, practice=False):
        self.layout, self.data, self.practice = layout, Path(data), practice
        self.processes = {}
        self.url = None

    def start(self, settings, defaults, report=print):
        (self.data / "logs").mkdir(parents=True, exist_ok=True)
        ports = {"page": free_port(PAGE_PORT)}
        for game in GAMES:
            ports[game] = free_port()
        for service in SERVICES:  # the games first: the gateway checks them when it starts
            port = ports["page"] if service == "gateway" else ports[service]
            env = service_env(service, self.layout, self.data, settings, defaults, ports, dict(os.environ),
                              practice=self.practice)
            errors = open(self.data / "logs" / f"{service}.err", "w", encoding="utf-8")
            self.processes[service] = subprocess.Popen(
                command(service, self.layout, port), cwd=self.layout.app / service, env=env,
                stdout=subprocess.DEVNULL, stderr=errors, creationflags=NO_WINDOW)
            report(f"Starting {service}...")
        self.url = f"http://127.0.0.1:{ports['page']}"
        self.wait_ready(settings, report)
        (self.data / "url.txt").write_text(self.url, encoding="utf-8")
        return self.url

    def wait_ready(self, settings, report):
        deadline = time.time() + READY_SECONDS
        while time.time() < deadline:
            for service, process in self.processes.items():
                if process.poll() is not None:
                    raise RuntimeError(f"The {service} stopped while starting. " + self.last_error(service, settings))
            try:
                with urllib.request.urlopen(self.url + "/api/health/games", timeout=3) as answer:
                    states = json.loads(answer.read())
                waiting = [game for game, state in states.items() if state != "up"]
                if not waiting:
                    report("Ready.")
                    return
                report("Waiting for: " + ", ".join(waiting))
            except (OSError, ValueError):
                report("Waiting for the gateway...")
            time.sleep(1)
        raise RuntimeError("The arcade did not start in time. " + self.last_error("kitchen", settings))

    def last_error(self, service, settings):
        try:
            lines = (self.data / "logs" / f"{service}.err").read_text(encoding="utf-8").strip().splitlines()
        except OSError:
            lines = []
        return hide_key(lines[-1], settings)[:300] if lines else f"See {self.data / 'logs'}."

    def stop(self):
        for process in self.processes.values():
            if process.poll() is None:
                process.terminate()
        for process in self.processes.values():
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
        self.processes = {}


def one_at_a_time(data):
    """A lock in the player's folder, so a second launcher does not start a second arcade on the same data.
    Returns the open lock file (keep it open), or None if another launcher holds it."""
    Path(data).mkdir(parents=True, exist_ok=True)
    handle = open(Path(data) / "launcher.lock", "a+")
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle
    except OSError:
        handle.close()
        return None


# --- the window ---

def setup_dialog(root, layout, data, settings, defaults):
    """The first-run pop-up. Returns True when the player saved, False when they closed it."""
    import tkinter as tk
    from tkinter import ttk

    window = tk.Toplevel(root)
    window.title(f"{APP_NAME}: settings")
    window.resizable(False, False)
    window.grab_set()
    frame = ttk.Frame(window, padding=16)
    frame.grid()
    model = f"{defaults.get('LLM_PROVIDER', '?')} / {defaults.get('LLM_MODEL', '?')}"
    ttk.Label(frame, text="Welcome to AI Arcade!", font=("TkDefaultFont", 13, "bold")).grid(columnspan=3, sticky="w")
    ttk.Label(frame, text=f"The games need a model key (model: {model}).\n"
                          "It is saved only on this computer, in your own settings file.",
              justify="left").grid(columnspan=3, sticky="w", pady=(4, 10))
    key = tk.StringVar(value=settings.get("LLM_API_KEY", ""))
    email = tk.StringVar(value=settings.get("SMTP_USER", ""))
    app_password = tk.StringVar(value=settings.get("SMTP_PASSWORD", ""))
    ttk.Label(frame, text="Model key (required)").grid(row=2, column=0, sticky="w")
    ttk.Entry(frame, textvariable=key, show="•", width=42).grid(row=2, column=1, sticky="we")
    status = ttk.Label(frame, text="", wraplength=420, justify="left")
    status.grid(row=3, column=0, columnspan=3, sticky="w", pady=(4, 8))

    def try_key():
        status.config(text="Testing the key...")
        candidate = {**settings, "LLM_API_KEY": key.get().strip()}

        def run():
            worked, message = test_key(layout, data, candidate, defaults)
            window.after(0, lambda: status.config(text=("✔ " if worked else "✘ ") + message))
        threading.Thread(target=run, daemon=True).start()

    ttk.Button(frame, text="Test key", command=try_key).grid(row=2, column=2, padx=(6, 0))
    ttk.Label(frame, text="Optional, for \"Forgot password\" (a Gmail address and its app password):",
              justify="left").grid(row=4, column=0, columnspan=3, sticky="w", pady=(6, 2))
    ttk.Label(frame, text="Email").grid(row=5, column=0, sticky="w")
    ttk.Entry(frame, textvariable=email, width=42).grid(row=5, column=1, sticky="we")
    ttk.Label(frame, text="App password").grid(row=6, column=0, sticky="w")
    ttk.Entry(frame, textvariable=app_password, show="•", width=42).grid(row=6, column=1, sticky="we")
    ttk.Label(frame, text="Without an email, the sign-in page says \"Password reset is off\".",
              foreground="gray").grid(row=7, column=0, columnspan=3, sticky="w", pady=(2, 10))
    saved = tk.BooleanVar(value=False)

    def save():
        if not key.get().strip():
            status.config(text="✘ Please paste your model key first.")
            return
        settings.update({"LLM_API_KEY": key.get().strip(), "SMTP_USER": email.get().strip(),
                         "SMTP_PASSWORD": app_password.get().strip()})
        save_settings(data, settings)
        saved.set(True)
        window.destroy()

    buttons = ttk.Frame(frame)
    buttons.grid(row=8, column=0, columnspan=3, sticky="e")
    ttk.Button(buttons, text="Cancel", command=window.destroy).grid(row=0, column=0, padx=4)
    ttk.Button(buttons, text="Save and start", command=save).grid(row=0, column=1)
    root.wait_window(window)
    return saved.get()


def run_window(layout, data, settings, defaults, practice, open_browser):
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title(APP_NAME)
    root.resizable(False, False)
    if needs_setup(settings, defaults) and not practice:
        root.withdraw()
        if not setup_dialog(root, layout, data, settings, defaults):
            root.destroy()
            return
        root.deiconify()
    arcade = Arcade(layout, data, practice)
    frame = ttk.Frame(root, padding=18)
    frame.grid()
    ttk.Label(frame, text=APP_NAME, font=("TkDefaultFont", 15, "bold")).grid(sticky="w")
    status = ttk.Label(frame, text="Starting the games...", wraplength=380, justify="left")
    status.grid(sticky="w", pady=(6, 4))
    ttk.Label(frame, text="Keep this window open while you play. Closing it stops the games.",
              foreground="gray").grid(sticky="w", pady=(0, 10))
    buttons = ttk.Frame(frame)
    buttons.grid(sticky="w")
    open_button = ttk.Button(buttons, text="Open the arcade", state="disabled",
                             command=lambda: webbrowser.open(arcade.url))
    open_button.grid(row=0, column=0, padx=(0, 6))

    def show(text):
        root.after(0, lambda: status.config(text=text))

    def start():
        try:
            url = arcade.start(settings, defaults, report=show)
        except Exception as problem:  # shown to the player in words, with no key in it
            root.after(0, lambda: status.config(text="Could not start: " + hide_key(str(problem), settings)))
            arcade.stop()
            return
        show(f"The arcade is open at {url}")
        root.after(0, lambda: open_button.config(state="normal"))
        if open_browser:
            webbrowser.open(url)

    def change_settings():
        if setup_dialog(root, layout, data, settings, defaults):
            open_button.config(state="disabled")
            arcade.stop()
            show("Restarting with the new settings...")
            threading.Thread(target=start, daemon=True).start()

    def close():
        status.config(text="Stopping the games...")
        root.update_idletasks()
        arcade.stop()
        root.destroy()

    ttk.Button(buttons, text="Settings...", command=change_settings).grid(row=0, column=1, padx=(0, 6))
    ttk.Button(buttons, text="Stop and close", command=close).grid(row=0, column=2)
    root.protocol("WM_DELETE_WINDOW", close)
    threading.Thread(target=start, daemon=True).start()
    try:
        root.mainloop()
    finally:
        arcade.stop()


def run_without_window(layout, data, settings, defaults, practice, stop_file):
    """For the release check: start, say READY with the address, and stop when the stop file appears."""
    if needs_setup(settings, defaults) and not practice:
        print("No model key yet: open the launcher with its window once, or use --practice.", file=sys.stderr)
        return 2
    arcade = Arcade(layout, data, practice)
    try:
        url = arcade.start(settings, defaults, report=lambda text: print(text, flush=True))
        print(f"READY {url}", flush=True)
        while not (stop_file and Path(stop_file).exists()):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    except RuntimeError as problem:
        print(hide_key(str(problem), settings), file=sys.stderr)
        return 1
    finally:
        arcade.stop()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--data", help="the player's folder (default: the usual one for this computer)")
    parser.add_argument("--practice", action="store_true", help="the free practice model, no key needed")
    parser.add_argument("--no-window", action="store_true", help="no window, for the release check")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--stop-file", help="with --no-window: stop when this file appears")
    parser.add_argument("--serve", choices=SERVICES, help=argparse.SUPPRESS)  # used by the launcher itself
    parser.add_argument("--port", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--check-key", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    layout = Layout(Path(__file__).resolve().parent.parent.parent)
    if args.serve:
        serve(args.serve, args.port, layout)
        return 0
    if args.check_key:
        check_key(layout)
        return 0
    data = Path(args.data) if args.data else data_dir()
    lock = one_at_a_time(data)
    if lock is None:
        url_file = data / "url.txt"
        if url_file.exists() and not args.no_window:
            webbrowser.open(url_file.read_text(encoding="utf-8").strip())
        print("AI Arcade is already running.", file=sys.stderr)
        return 0
    settings = load_settings(data)
    if ensure_secrets(settings):
        save_settings(data, settings)
    defaults = read_defaults(layout.app / "player" / DEFAULTS_FILE)
    if args.no_window:
        return run_without_window(layout, data, settings, defaults, args.practice, args.stop_file)
    run_window(layout, data, settings, defaults, args.practice, not args.no_browser)
    return 0


if __name__ == "__main__":
    sys.exit(main())
