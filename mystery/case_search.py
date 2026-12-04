import re

from case import DATA

FILES = DATA / "case_files"
BEST = 2
STOP_WORDS = {"the", "and", "was", "were", "what", "where", "when", "who", "why", "how", "did", "does", "for",
              "with", "this", "that", "are", "you", "about", "there", "from", "have", "has", "had", "her",
              "his", "she", "him", "they", "them", "can", "could", "would", "any", "which", "into", "only"}


def words(text):
    return {word for word in re.findall(r"[a-z0-9']+", text.lower()) if len(word) >= 3 and word not in STOP_WORDS}


def load_passages():
    passages = []
    for path in sorted(FILES.glob("*.md")):
        heading, lines = path.stem, []
        for line in path.read_text(encoding="utf-8").splitlines() + ["# "]:
            if line.startswith("# "):
                if "".join(lines).strip():
                    passages.append({"source": heading, "text": " ".join(lines).strip()})
                heading, lines = line[2:].strip(), []
            elif line.strip():
                lines.append(line.strip())
    return passages


PASSAGES = load_passages()


def search(question, limit=BEST):
    wanted = words(question)
    scored = [(len(wanted & words(p["source"] + " " + p["text"])), p) for p in PASSAGES]
    scored = [item for item in scored if item[0] > 0]
    scored.sort(key=lambda item: -item[0])
    return [passage for _, passage in scored[:limit]]
