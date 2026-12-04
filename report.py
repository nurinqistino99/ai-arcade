"""Cost and latency report (brief section 7, handout Stage 9).

Plays each game with a fixed scenario: one warm-up run (not counted), then RUNS_PER_GAME counted runs.
Every model call is recorded (shared/recorder.py) with tokens from the model's own reply. Prices are read
from .env, so a price change needs no code change.

    gateway\\.venv\\Scripts\\python.exe report.py              (asks "Continue? (y/n)" first)
    gateway\\.venv\\Scripts\\python.exe report.py --runs 2     (a short test; use LLM_PROVIDER=fake for free)

Each game runs in its own .venv (the three AI frameworks cannot share one), so this script starts the game's
own Python with --play, which plays the runs and hands the recorded calls back in a JSON file.
"""
import argparse
import csv
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import date as Date, datetime, timezone
from pathlib import Path

import arcade  # loads .env (prices and models)

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
GAMES = ["mystery", "kitchen", "quiz"]
PLAYER = "AR-REPORT"

RUNS_PER_GAME = 20
WARMUP_RUNS = 1
SPENDING_LIMIT_USD = 5.0
# The .env names of the prices (US dollars per million tokens). The values are read each time they are used.
# A model can have its own price: PRICE_INPUT_PER_M_<MODEL>, the model name in capitals with other signs as _.
PRICE_INPUT_PER_M = "PRICE_INPUT_PER_M"
PRICE_OUTPUT_PER_M = "PRICE_OUTPUT_PER_M"
# The fixed script for each game. Never change it between runs, or the averages mean nothing.
SCENARIOS = {
    "mystery": [
        ("ask", "s1", "Where were you when the lights went out?"),
        ("ask", "s3", "What did you see during the blackout?"),
        ("ask", "s4", "Did you notice anything strange near the Library?"),
        ("search", "r1"),
        ("files", "Where is the fuse box?"),
        ("accuse", "s1", "w1"),
        ("confirm", True),
    ],
    "kitchen": {"ingredients": ["rice", "egg", "spinach", "carrot", "garlic"], "allergies": [], "servings": 2},
    "quiz": {"topic": "Space", "rounds": 5, "choice": 0},
}
# Recorded model calls one run is expected to make (kitchen: more if the critic asks for a redo).
CALLS_PER_RUN = {"mystery": 5, "kitchen": 4, "quiz": 30}
CSV_COLUMNS = ["game", "run", "step", "started_at", "ended_at", "latency_s", "input_tokens", "output_tokens",
               "cost_usd", "outcome", "retries", "model"]


# --- numbers ---

def percentile(values, share):
    """Nearest rank: sort the values and take the one share of the way up (0.5 = p50, 0.95 = p95)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def price(kind, model=None):
    """The price per million tokens from .env: the model's own price if set, otherwise the default, otherwise 0."""
    name = f"PRICE_{kind}_PER_M"
    if model:
        own = os.environ.get(f"{name}_{re.sub(r'[^A-Z0-9]', '_', str(model).upper())}", "").strip()
        if own:
            return float(own)
    return float(os.environ.get(name, "").strip() or 0)


def cost(call):
    return (call["input_tokens"] * price("INPUT", call["model"])
            + call["output_tokens"] * price("OUTPUT", call["model"])) / 1_000_000


def runs_from_calls(calls):
    by_run = defaultdict(list)
    for call in calls:
        by_run[call["run"]].append(call)
    return [{"run": number, "calls": group, "actions": [],
             "seconds": max(c["ended"] for c in group) - min(c["started"] for c in group)}
            for number, group in sorted(by_run.items())]


def summarise(game, calls, runs=None):
    """The numbers for one game. runs (optional) adds the whole-game and per-action times play_one measured."""
    runs = runs if runs is not None else runs_from_calls(calls)
    latencies = [c["seconds"] for c in calls]
    actions = [a["seconds"] for r in runs for a in r.get("actions", [])]
    game_seconds = [r["seconds"] for r in runs]
    costs = [sum(cost(c) for c in r["calls"]) for r in runs]
    per_run = [len(r["calls"]) for r in runs]
    share = (lambda count: count / len(calls)) if calls else (lambda count: 0.0)
    return {
        "game": game,
        "runs": len(runs),
        "runs_failed": sum(1 for r in runs if r.get("error")),
        "calls_avg": statistics.mean(per_run) if runs else 0,
        "calls_max": max(per_run, default=0),
        "latency_call_avg": statistics.mean(latencies) if latencies else 0.0,
        "latency_call_p50": percentile(latencies, 0.5),
        "latency_call_p95": percentile(latencies, 0.95),
        "action_p50": percentile(actions, 0.5),
        "action_p95": percentile(actions, 0.95),
        "latency_game_avg": statistics.mean(game_seconds) if runs else 0.0,
        "latency_game_p95": percentile(game_seconds, 0.95),
        "tokens_in_avg": sum(c["input_tokens"] for c in calls) / len(runs) if runs else 0,
        "tokens_out_avg": sum(c["output_tokens"] for c in calls) / len(runs) if runs else 0,
        "cost_game_avg": statistics.mean(costs) if runs else 0.0,
        "cost_game_max": max(costs, default=0.0),
        "error_rate": share(sum(1 for c in calls if c["outcome"] != "ok")),
        "retry_rate": share(sum(1 for c in calls if c["retries"])),
    }


# --- playing (inside the game's own Python) ---

def play_one(game, scenario):
    """Play one whole game with the fixed scenario. Returns the time of each player action and of the game."""
    actions = []

    def timed(name, action):
        started = time.time()
        try:
            return action()
        finally:
            actions.append({"action": name, "seconds": time.time() - started})

    started = time.time()
    if game == "mystery":
        import games
        game_id = games.new_game(PLAYER)["id"]
        for step in scenario:
            kind = step[0]
            if kind == "confirm":
                timed(kind, lambda: games.confirm(game_id, PLAYER, step[1]))
                continue
            turn = {"ask": lambda: {"suspect": step[1], "question": step[2]},
                    "search": lambda: {"room": step[1]},
                    "files": lambda: {"question": step[1]},
                    "accuse": lambda: {"suspect": step[1], "weapon": step[2]}}[kind]()
            timed(kind, lambda: games.act(game_id, PLAYER, {"action": kind, **turn}))
    elif game == "kitchen":
        from flow import run_order
        timed("order", lambda: run_order(scenario["ingredients"], scenario["allergies"], scenario["servings"]))
    elif game == "quiz":
        import engine
        match = engine.new_game(PLAYER, scenario["topic"])
        for _ in range(scenario["rounds"]):
            timed("next", match.next_round)
            timed("answer", lambda: match.answer(PLAYER, scenario["choice"]))
            timed("finish", match.finish_round)
    return {"seconds": time.time() - started, "actions": actions}


def play_child(args):
    """--play: runs in the game's own .venv. Plays warm-up + counted runs, stops at the spending limit."""
    sys.path.insert(0, str(ROOT / args.play))
    if args.play == "mystery":
        os.environ["MYSTERY_DB"] = str(Path(tempfile.mkdtemp()) / "report.db")
    import recorder
    runs, spent, stopped = [], 0.0, False
    for number in range(1 - args.warmup, args.runs + 1):  # run 0 is the warm-up
        recorder.RUN, before = number, len(recorder.CALLS)
        started, error, played = time.time(), None, {"actions": []}
        try:
            played = play_one(args.play, SCENARIOS[args.play])
        except Exception as problem:  # a model failure: keep its calls, note it, go on with the next run
            error = f"{type(problem).__name__}: {problem}"[:200]
        calls = recorder.CALLS[before:]
        run = {"game": args.play, "run": number, "seconds": played.get("seconds", time.time() - started),
               "actions": played["actions"], "calls": calls, "error": error}
        runs.append(run)
        spent += sum(cost(c) for c in calls)
        label = "warm-up" if number == 0 else f"run {number}/{args.runs}"
        print(f"  {args.play} {label}: {run['seconds']:.1f} s, {len(calls)} calls, ${spent:.4f} for {args.play} so far"
              + (f", problem: {error}" if error else ""), flush=True)
        if spent >= args.limit_left:
            stopped = True
            print(f"  Spending limit reached in {args.play}. Stopping.", flush=True)
            break
    Path(args.out).write_text(json.dumps({"runs": runs, "stopped": stopped}), encoding="utf-8")
    return 0


def python_of(game):
    folder = ROOT / game / ".venv"
    return folder / "Scripts" / "python.exe" if os.name == "nt" else folder / "bin" / "python"


def play_game(game, runs, warmup, limit_left):
    """Start the game's own Python to play its runs, and read back what it recorded."""
    handle, out = tempfile.mkstemp(suffix=f"_{game}.json")
    os.close(handle)
    try:
        subprocess.run([str(python_of(game)), str(ROOT / "report.py"), "--play", game, "--runs", str(runs),
                        "--warmup", str(warmup), "--limit-left", str(limit_left), "--out", out],
                       cwd=ROOT / game, check=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        return json.loads(Path(out).read_text(encoding="utf-8"))
    finally:
        os.remove(out)


# --- the files ---

def iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec="milliseconds")


def money(value):
    return f"${value:.4f}"


def table(rows):
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
    return "\n".join(lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows[1:]])


def game_table(s):
    return table([
        ["Measure", "Value"],
        ["Runs counted", f"{s['runs']} ({s['runs_failed']} with a problem)"],
        ["Model calls per game", f"average {s['calls_avg']:.1f}, maximum {s['calls_max']}"],
        ["Latency per call", f"average {s['latency_call_avg']:.2f} s, p50 {s['latency_call_p50']:.2f} s, "
                             f"p95 {s['latency_call_p95']:.2f} s"],
        ["Latency per player action", f"p50 {s['action_p50']:.2f} s, p95 {s['action_p95']:.2f} s"],
        ["Latency per whole game", f"average {s['latency_game_avg']:.1f} s, p95 {s['latency_game_p95']:.1f} s"],
        ["Tokens per game", f"input {s['tokens_in_avg']:.0f}, output {s['tokens_out_avg']:.0f} (average)"],
        ["Cost per game", f"average {money(s['cost_game_avg'])}, most expensive run {money(s['cost_game_max'])}"],
        ["Error and retry rate", f"{s['error_rate']:.1%} of calls failed, {s['retry_rate']:.1%} were retries"],
    ])


def costliest_step(calls):
    totals, measure = defaultdict(float), "cost"
    if not any(cost(c) for c in calls):
        measure = "tokens" if any(c["input_tokens"] + c["output_tokens"] for c in calls) else "time"
    for c in calls:
        value = {"cost": cost(c), "tokens": c["input_tokens"] + c["output_tokens"], "time": c["seconds"]}[measure]
        totals[f"{c['game']} / {c['step']}"] += value
    if not totals:
        return "No model calls were recorded."
    step, value = max(totals.items(), key=lambda item: item[1])
    share = value / sum(totals.values()) if sum(totals.values()) else 0
    return f"The step that costs the most ({measure}) is **{step}**: {share:.0%} of the {measure} of all counted calls."


def comparison(before, after, change):
    rows = [["Game", "Measure", "Before", "After"]]
    for game in GAMES:
        if game in before and game in after:
            for key, label, show in (("cost_game_avg", "Cost per game", money),
                                     ("latency_game_avg", "Latency per game", lambda v: f"{v:.1f} s"),
                                     ("calls_avg", "Calls per game", lambda v: f"{v:.1f}"),
                                     ("tokens_in_avg", "Input tokens per game", lambda v: f"{v:.0f}"),
                                     ("tokens_out_avg", "Output tokens per game", lambda v: f"{v:.0f}")):
                rows.append([game, label, show(before[game][key]), show(after[game][key])])
    return f"Change tested: **{change}**\n\n" + table(rows)


def write_report(rows, out_dir=None, date=None, compare=None, change=None):
    """Write cost_report_<date>.csv (one row per model call), cost_report_<date>.md and summary.json.
    Warm-up runs (run 0) are left out of every file."""
    out_dir = Path(out_dir or REPORTS)
    out_dir.mkdir(parents=True, exist_ok=True)
    date = date or Date.today().isoformat()
    counted = sorted((r for r in rows if r["run"] >= 1), key=lambda r: (GAMES.index(r["game"]), r["run"]))
    calls = [dict(c, game=r["game"], run=r["run"]) for r in counted for c in sorted(r["calls"], key=lambda c: c["started"])]

    paths = {"csv": out_dir / f"cost_report_{date}.csv", "md": out_dir / f"cost_report_{date}.md",
             "summary": out_dir / "summary.json"}
    with open(paths["csv"], "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(CSV_COLUMNS)
        for c in calls:
            writer.writerow([c["game"], c["run"], c["step"], iso(c["started"]), iso(c["ended"]), f"{c['seconds']:.3f}",
                             c["input_tokens"], c["output_tokens"], f"{cost(c):.8f}", c["outcome"], c["retries"],
                             c["model"]])

    played = [g for g in GAMES if any(r["game"] == g for r in counted)]
    summaries = {g: summarise(g, [c for c in calls if c["game"] == g], [r for r in counted if r["game"] == g])
                 for g in played}
    models = Counter(c["model"] for c in calls)
    summary = {"date": date, "model": models.most_common(1)[0][0] if models else arcade.setting("LLM_MODEL", ""),
               "models": sorted(models), "price_input_per_m": price("INPUT"), "price_output_per_m": price("OUTPUT"),
               "runs_per_game": max((s["runs"] for s in summaries.values()), default=0), **summaries}
    paths["summary"].write_text(json.dumps(summary, indent=2), encoding="utf-8")

    whole = summarise("arcade", calls, counted)
    per_game = statistics.mean(s["cost_game_avg"] for s in summaries.values()) if summaries else 0.0
    by_model = [["Model", "Calls", "Input tokens", "Output tokens", "Price in / out per M", "Cost"]]
    for model, count in models.most_common():
        mine = [c for c in calls if c["model"] == model]
        by_model.append([model, count, sum(c["input_tokens"] for c in mine), sum(c["output_tokens"] for c in mine),
                         f"${price('INPUT', model)} / ${price('OUTPUT', model)}", money(sum(cost(c) for c in mine))])
    parts = [
        f"# Cost and latency report, {date}",
        f"Model: {summary['model']} (all models used: {', '.join(summary['models']) or 'none'}). "
        f"Default prices from .env: ${summary['price_input_per_m']} input and ${summary['price_output_per_m']} output "
        f"per million tokens. Token counts come from each model reply. Warm-up runs are not counted.",
        "Fixed scenarios: Midnight Mansion = 3 interrogations, 1 room search, 1 case-file question, 1 accusation; "
        "Fridge Wars = rice, egg, spinach, carrot, garlic (no allergies, 2 servings); Quiz Showdown = 5 rounds on "
        "Space, the player always picks the first option at once.",
    ]
    for game in played:
        parts += [f"## {game.capitalize()}", game_table(summaries[game])]
    parts += ["## Whole arcade", game_table(whole),
              "## By model", table(by_model),
              "## Estimate",
              f"An average game (the three games played equally often) costs {money(per_game)}: about "
              f"**{money(per_game * 100)} per 100 games** and **{money(per_game * 1000)} per 1,000 games**.",
              table([["Game", "Per game", "Per 100 games", "Per 1,000 games"]]
                    + [[g, money(s["cost_game_avg"]), money(s["cost_game_avg"] * 100), money(s["cost_game_avg"] * 1000)]
                       for g, s in summaries.items()]),
              costliest_step(calls),
              "## One change to cut cost or latency"]
    if compare and Path(compare).exists():
        before = json.loads(Path(compare).read_text(encoding="utf-8"))
        parts.append(comparison(before, summaries, change or "(not described)"))
    else:
        parts.append("Not tested in this run. Run again with --compare reports/summary_previous.json "
                     "--change \"what you changed\" to show before and after.")
    paths["md"].write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return paths


# --- the runner ---

def parse(argv):
    parser = argparse.ArgumentParser(description="Cost and latency report for AI Arcade")
    parser.add_argument("--runs", type=int, default=RUNS_PER_GAME)
    parser.add_argument("--warmup", type=int, default=WARMUP_RUNS)
    parser.add_argument("--yes", action="store_true", help="do not ask Continue? (for tests)")
    parser.add_argument("--compare", help="an earlier summary.json to compare with")
    parser.add_argument("--change", help="the change being tested, in words")
    parser.add_argument("--play", choices=GAMES, help=argparse.SUPPRESS)
    parser.add_argument("--limit-left", type=float, default=SPENDING_LIMIT_USD, help=argparse.SUPPRESS)
    parser.add_argument("--out", help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    if args.play:
        return play_child(args)
    expected = sum(CALLS_PER_RUN[g] * (args.runs + args.warmup) for g in GAMES)
    print(f"Model: {'practice (fake, free)' if arcade.is_fake() else arcade.setting('LLM_MODEL', '?')}. "
          f"Prices: ${price('INPUT')} input, ${price('OUTPUT')} output per million tokens.")
    print(f"About to play {args.warmup} warm-up + {args.runs} counted runs of each game: "
          f"about {expected} model calls (more if the kitchen redoes a dish). Spending limit ${SPENDING_LIMIT_USD}.")
    if not args.yes and input("Continue? (y/n) ").strip().lower() != "y":
        print("Nothing was played.")
        return 1
    previous = REPORTS / "summary.json"
    if previous.exists():
        shutil.copyfile(previous, REPORTS / "summary_previous.json")  # kept for --compare
    spent, rows = 0.0, []
    for game in GAMES:
        print(f"Playing {game}...", flush=True)
        result = play_game(game, args.runs, args.warmup, SPENDING_LIMIT_USD - spent)
        rows += result["runs"]
        spent += sum(cost(c) for r in result["runs"] for c in r["calls"])
        if result["stopped"]:
            print(f"Spending limit of ${SPENDING_LIMIT_USD} reached after {game}; the report covers what was played.")
            break
    paths = write_report(rows, out_dir=REPORTS, compare=args.compare, change=args.change)
    print(f"Spent about {money(spent)}. Report: {paths['md']}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
