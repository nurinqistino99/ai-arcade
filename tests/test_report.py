"""Stage 9: report.py, the cost and latency report (brief section 7 and the files in 10.1)."""
import csv
import json

import pytest

import report

CSV_COLUMNS = "game,run,step,started_at,ended_at,latency_s,input_tokens,output_tokens,cost_usd,outcome,retries,model"
SUMMARY_KEYS = {"runs", "calls_avg", "latency_call_avg", "latency_call_p50", "latency_call_p95", "latency_game_avg",
                "latency_game_p95", "tokens_in_avg", "tokens_out_avg", "cost_game_avg", "cost_game_max", "error_rate"}


def call(game="quiz", run=1, step="writer", seconds=1.0, tokens_in=1000, tokens_out=100, model="m", outcome="ok",
         retries=0, started=1_700_000_000.0):
    return {"game": game, "run": run, "step": step, "started": started, "ended": started + seconds,
            "seconds": seconds, "input_tokens": tokens_in, "output_tokens": tokens_out, "model": model,
            "outcome": outcome, "retries": retries}


def run(game, number, calls, seconds=10.0, actions=(1.0, 2.0)):
    return {"game": game, "run": number, "seconds": seconds, "error": None, "calls": calls,
            "actions": [{"action": f"a{i}", "seconds": s} for i, s in enumerate(actions)]}


@pytest.fixture
def prices(monkeypatch):
    monkeypatch.setenv("PRICE_INPUT_PER_M", "2.0")
    monkeypatch.setenv("PRICE_OUTPUT_PER_M", "8.0")
    monkeypatch.delenv("PRICE_INPUT_PER_M_CHEAP_MODEL_1", raising=False)
    monkeypatch.delenv("PRICE_OUTPUT_PER_M_CHEAP_MODEL_1", raising=False)


# --- the handout's settings ---

def test_the_handout_numbers():
    assert report.RUNS_PER_GAME == 20 and report.WARMUP_RUNS == 1 and report.SPENDING_LIMIT_USD == 5.0
    assert set(report.SCENARIOS) == {"mystery", "kitchen", "quiz"}


def test_the_fixed_scenarios_match_the_brief():
    mystery = [step[0] for step in report.SCENARIOS["mystery"]]
    assert mystery.count("ask") == 3 and mystery.count("search") == 1 and mystery.count("files") == 1
    assert mystery[-2:] == ["accuse", "confirm"]
    assert len(report.SCENARIOS["kitchen"]["ingredients"]) == 5
    assert report.SCENARIOS["quiz"]["rounds"] == 5


# --- percentile ---

def test_percentile_sorts_and_picks_the_nearest_rank():
    values = [5, 1, 4, 2, 3, 6, 7, 8, 9, 10]
    assert report.percentile(values, 0.5) == 5
    assert report.percentile(values, 0.95) == 10
    assert report.percentile([3.0], 0.95) == 3.0
    assert report.percentile([], 0.5) == 0.0


# --- cost: prices come from .env, per model ---

def test_cost_uses_the_prices_in_env(prices):
    assert report.cost(call(tokens_in=1_000_000, tokens_out=0)) == pytest.approx(2.0)
    assert report.cost(call(tokens_in=500_000, tokens_out=250_000)) == pytest.approx(1.0 + 2.0)


def test_a_model_can_have_its_own_price(prices, monkeypatch):
    monkeypatch.setenv("PRICE_INPUT_PER_M_CHEAP_MODEL_1", "0.5")
    monkeypatch.setenv("PRICE_OUTPUT_PER_M_CHEAP_MODEL_1", "1.0")
    assert report.cost(call(model="cheap-model.1", tokens_in=1_000_000, tokens_out=1_000_000)) == pytest.approx(1.5)
    assert report.cost(call(model="other", tokens_in=1_000_000, tokens_out=0)) == pytest.approx(2.0)


def test_a_price_change_needs_no_code_change(prices, monkeypatch):
    before = report.cost(call())
    monkeypatch.setenv("PRICE_INPUT_PER_M", "4.0")
    assert report.cost(call()) > before


def test_the_practice_model_costs_nothing(monkeypatch):
    monkeypatch.delenv("PRICE_INPUT_PER_M", raising=False)
    monkeypatch.delenv("PRICE_OUTPUT_PER_M", raising=False)
    assert report.cost(call(model="fake")) == 0.0


# --- summarise ---

def test_summarise_gives_every_number_the_checker_reads(prices):
    runs = [run("quiz", 1, [call(seconds=1.0), call(seconds=3.0, outcome="failed", retries=1)], seconds=10.0),
            run("quiz", 2, [call(seconds=2.0)], seconds=20.0, actions=(5.0,))]
    summary = report.summarise("quiz", [c for r in runs for c in r["calls"]], runs)
    assert SUMMARY_KEYS <= set(summary)
    assert summary["runs"] == 2
    assert summary["calls_avg"] == 1.5 and summary["calls_max"] == 2
    assert summary["latency_call_avg"] == pytest.approx(2.0)
    assert summary["latency_game_avg"] == pytest.approx(15.0)
    assert summary["action_p50"] == 2.0 and summary["action_p95"] == 5.0
    assert summary["error_rate"] == pytest.approx(1 / 3)
    assert summary["retry_rate"] == pytest.approx(1 / 3)
    one_call = (1000 * 2.0 + 100 * 8.0) / 1_000_000
    assert summary["cost_game_avg"] == pytest.approx(1.5 * one_call)
    assert summary["cost_game_max"] == pytest.approx(2 * one_call)


# --- write_report: the exact files the checker reads ---

def test_write_report_makes_the_three_files_with_the_exact_columns(prices, tmp_path):
    rows = [run("mystery", n, [call(game="mystery", run=n, step="interrogate", model="m")]) for n in (1, 2)]
    rows += [run("quiz", 1, [call(run=1, model="m"), call(run=1, step="host", model="cheap")])]
    paths = report.write_report(rows, out_dir=tmp_path, date="2026-12-04")

    with open(tmp_path / "cost_report_2026-12-04.csv", newline="", encoding="utf-8") as file:
        lines = list(csv.reader(file))
    assert ",".join(lines[0]) == CSV_COLUMNS
    assert len(lines) == 1 + 4, "one row per model call"
    assert lines[1][0] == "mystery" and lines[1][1] == "1" and lines[1][2] == "interrogate"

    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert {"price_input_per_m", "price_output_per_m", "model", "date"} <= set(summary)
    assert summary["price_input_per_m"] == 2.0 and summary["date"] == "2026-12-04"
    assert SUMMARY_KEYS <= set(summary["mystery"]) and SUMMARY_KEYS <= set(summary["quiz"])

    text = (tmp_path / "cost_report_2026-12-04.md").read_text(encoding="utf-8")
    for words in ("per 100 games", "per 1,000 games", "costs the most", "By model", "Whole arcade"):
        assert words in text
    assert set(paths) == {"md", "csv", "summary"}


def test_the_report_compares_with_an_earlier_run(prices, tmp_path):
    before = {"quiz": {"cost_game_avg": 0.02, "latency_game_avg": 40.0, "calls_avg": 30, "tokens_in_avg": 9000,
                       "tokens_out_avg": 900}}
    (tmp_path / "before.json").write_text(json.dumps(before), encoding="utf-8")
    rows = [run("quiz", 1, [call(run=1)])]
    report.write_report(rows, out_dir=tmp_path, date="2026-12-04", compare=tmp_path / "before.json",
                        change="A cheaper model for the quiz host")
    text = (tmp_path / "cost_report_2026-12-04.md").read_text(encoding="utf-8")
    assert "A cheaper model for the quiz host" in text and "Before" in text and "After" in text


def test_warm_up_runs_never_reach_the_files(prices, tmp_path):
    rows = [run("quiz", 0, [call(run=0)]), run("quiz", 1, [call(run=1)])]
    report.write_report(rows, out_dir=tmp_path, date="2026-12-04")
    lines = (tmp_path / "cost_report_2026-12-04.csv").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and lines[1].split(",")[1] == "1"
    assert json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))["quiz"]["runs"] == 1


# --- the runner ---

def test_the_runner_asks_before_spending_and_stops_on_no(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda prompt: "n")
    played = []
    monkeypatch.setattr(report, "play_game", lambda *a, **k: played.append(a))
    assert report.main(["--runs", "2"]) == 1
    assert played == []
    assert "model calls" in capsys.readouterr().out


def test_the_runner_stops_when_the_spending_limit_is_reached(prices, monkeypatch, tmp_path):
    expensive = [call(tokens_in=2_000_000, tokens_out=0)]  # $4 a run

    def play_game(game, runs, warmup, limit_left):
        played.append((game, limit_left))
        return {"runs": [run(game, 1, expensive)], "stopped": limit_left < 4}

    played = []
    monkeypatch.setattr(report, "play_game", play_game)
    monkeypatch.setattr(report, "REPORTS", tmp_path)
    report.main(["--runs", "1", "--yes"])
    assert played[0][1] == report.SPENDING_LIMIT_USD
    assert played[1][1] == pytest.approx(report.SPENDING_LIMIT_USD - 4.0)
    assert len(played) == 2, "the third game never starts once the limit is passed"


def test_one_whole_run_on_the_practice_model_for_every_game(tmp_path, monkeypatch):
    """End to end: each game's own Python plays the fixed scenario with the free practice model."""
    monkeypatch.setattr(report, "REPORTS", tmp_path)
    assert report.main(["--runs", "1", "--warmup", "0", "--yes"]) == 0
    lines = next(tmp_path.glob("cost_report_*.csv")).read_text(encoding="utf-8").splitlines()
    games = {line.split(",")[0] for line in lines[1:]}
    assert games == {"mystery", "kitchen", "quiz"}
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["quiz"]["calls_avg"] == 30, "5 rounds x (writer + 5 panel agents)"
    assert summary["mystery"]["calls_avg"] == 5, "3 questions, 1 search, 1 case-file question"
