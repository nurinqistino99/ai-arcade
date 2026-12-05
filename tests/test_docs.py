"""Phase 16: DEVELOPING.md is followed word for word, so every script and file it names must exist."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ["DEVELOPING.md", "ARCHITECTURE.md", "README.md"]


def named_files(text):
    """Paths written in the guides, such as scripts\\start_all.ps1 or web/server/api/[...path].ts."""
    found = re.findall(r"[\w.\-\[\]]+(?:[\\/][\w.\-\[\]]+)+\.(?:ps1|py|ts|vue|yml|json|md)\b", text)
    names = {re.sub(r"^(\[|\./)", "", name.replace("\\", "/")) for name in found}  # "[" from a markdown link
    # "dist/AI Arcade/..." is made by the build, not kept in the repository (and its space splits the name)
    return {name for name in names if not name.startswith(("Arcade/", "dist/"))}


@pytest.mark.parametrize("guide", GUIDES)
def test_every_file_a_guide_names_exists(guide):
    text = (ROOT / guide).read_text(encoding="utf-8")
    names = named_files(text)
    assert names, "the pattern found no file names at all"
    missing = [name for name in sorted(names)
               if "riddle" not in name and "<" not in name and not (ROOT / name).exists()
               and not any((ROOT / folder / name).exists() for folder in ("web", "web/app", "gateway"))]
    assert missing == [], f"{guide} names files that do not exist: {missing}"


def test_developing_covers_what_the_brief_asks_for():
    text = (ROOT / "DEVELOPING.md").read_text(encoding="utf-8")
    for heading in ["## Set up", "## Start and stop", "## Test", "## Folder map", "## Rules for collaborators",
                    "## How to add a game"]:
        assert heading in text, heading
    assert "never push straight to `main`" in text and "Never commit `.env`" in text


def test_architecture_has_the_click_path_the_failure_path_and_the_endpoints():
    text = (ROOT / "ARCHITECTURE.md").read_text(encoding="utf-8")
    for heading in ["## The diagram", "## The path of one click", "## The failure path", "## Endpoints"]:
        assert heading in text, heading
    for status in ["429", "401", "502", "503", "504"]:
        assert status in text, status


def test_readme_puts_the_player_first_and_gives_the_cost_per_game():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert text.index("## Play") < text.index("## Troubleshooting") < text.index("## For developers")
    for step in ["### 1. Download", "### 2. Install", "### 3. The first start", "### 4. Play"]:
        assert step in text, step
    assert "Test key" in text and "Password reset is off" in text
    assert "an average game costs about $0.0008" in text
