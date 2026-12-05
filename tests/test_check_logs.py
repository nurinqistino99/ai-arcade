"""Stage 11, Done when: follow one click through the log files, and prove no secret is in them."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_logs  # noqa: E402


def write(folder, service, *events):
    (folder / f"{service}.log").write_text(
        "".join(json.dumps({"service": service, "request_id": rid, "event": event}) + "\n" for rid, event in events),
        encoding="utf-8")


def test_one_click_is_found_in_every_service(tmp_path):
    write(tmp_path, "gateway", ("req_aaaaaaaaaaaa", "request"), ("req_bbbbbbbbbbbb", "request"))
    write(tmp_path, "mystery", ("req_aaaaaaaaaaaa", "model_call"), ("req_aaaaaaaaaaaa", "request"))
    found = check_logs.follow(tmp_path, "req_aaaaaaaaaaaa")
    assert [(l["service"], l["event"]) for l in found] == [("gateway", "request"), ("mystery", "model_call"),
                                                           ("mystery", "request")]


def test_a_secret_is_reported_as_found_without_being_printed(tmp_path):
    write(tmp_path, "gateway", ("req_aaaaaaaaaaaa", "request with Hunter2-Password"))
    report = check_logs.scan(tmp_path, {"the test password": "Hunter2-Password", "the model key": "sk-not-there-123"})
    assert report == {"the test password": True, "the model key": False}


def test_the_command_prints_found_or_not_found_but_never_the_secret(tmp_path):
    write(tmp_path, "quiz", ("req_aaaaaaaaaaaa", "request"))
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_logs.py"), "--folder", str(tmp_path),
                           "--password", "Hunter2-Password", "--request", "req_aaaaaaaaaaaa"],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Hunter2-Password" not in done.stdout
    assert "the test password: not found" in done.stdout and "quiz" in done.stdout
    assert done.returncode == 0


def test_recent_lists_the_last_clicks_at_the_gateway_with_their_request_ids(tmp_path):
    (tmp_path / "gateway.log").write_text("".join(json.dumps(
        {"service": "gateway", "event": "request", "request_id": f"req_00000000000{n}", "path": f"/p{n}",
         "status": 200, "time": f"t{n}"}) + "\n" for n in range(5)), encoding="utf-8")
    recent = check_logs.recent(tmp_path, 3)
    assert [line["request_id"] for line in recent] == ["req_000000000002", "req_000000000003", "req_000000000004"]
