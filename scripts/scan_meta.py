#!/usr/bin/env python3
"""List sentences that look like meta writing, so they can be read and judged.

Meta writing here means prose about the document, the research or the writing
process instead of about the subject. The finder knows eleven kinds:

  section announcement   "This chapter presents...", "The next section covers..."
  cross-reference        "As stated in Chapter One", "the table above", "see Section 2.3"
  search methods         "The literature search was conducted in PubMed..."
  sources read           "Only the abstracts were available", "the full text could not be accessed"
  review caveat          "This review is not exhaustive", "limited to studies in English"
  defensive note         "It is important to note that...", "No claim is made that..."
  process narration      "To avoid repetition...", "In order to keep this brief..."
  revision history       "In this revised version...", "as corrected by the supervisor"
  assistant phrasing     "Here is the revised paragraph:", "Let me know if..."
  placeholder            "[Citation needed]", "[insert figure]"
  document as subject    "The review covers three themes."

This is a candidate finder, not a verdict. Thesis and report work for a
supervisor or examiner should drop almost everything it lists (see "Academic and
evidence-sensitive writing" in references/meta-writing.md); in a status report or
a methods write-up the same sentence may be the content. Prompt-leak meta writing
("Here's the 500-word post you asked for") is mostly found by reading; only its
assistant-phrasing form has patterns here.

Measured on the shared corpus in tests/meta_corpus.json (December 2026): every
one of 120 meta sentences is listed and none of 60 ordinary thesis sentences is.
Sentences written later and never used to tune the patterns were caught about
nine times in ten, so a clean result is not proof the text is clean.

Patterns live in scripts/meta_patterns.json, the same file workguard and
academic-workflow use. Add a pattern there, and a sentence to the corpus, after
every new miss.

Usage:
    python scripts/scan_meta.py <file-or-dir> [--json]

It reads plain text and Markdown. Extract PDF and Office files first
(scripts/extract_untrusted.py). Exit code is always 0 unless the path cannot be
read (2).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PATTERN_FILE = Path(__file__).with_name("meta_patterns.json")
NORMALIZE = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"',
                           "–": "-", "—": "-", "‑": "-", " ": " "})
SENTENCE_END = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"(\[]?[A-Z0-9])")
MAX_SENTENCE = 2000
TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".rst", ".text"}


def _load(path: Path = PATTERN_FILE):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("categories"), dict):
        raise ValueError(f"unsupported pattern file: {path}")
    single = [(cat, re.compile(p, re.I)) for cat, pats in data["categories"].items() for p in pats]
    combos = [(c["category"], [re.compile(p, re.I) for p in c["all"]]) for c in data.get("combinations", [])]
    return single, combos, set(data.get("heading_categories", []))


SINGLE, COMBINATIONS, HEADING_CATEGORIES = _load()


def classify(sentence: str, heading: bool = False) -> list[tuple[str, str]]:
    """Return (kind, matched text) pairs for one sentence. Headings get only the kinds that fit a heading."""
    text = sentence.translate(NORMALIZE)[:MAX_SENTENCE]
    found: list[tuple[str, str]] = []
    for cat, rx in SINGLE:
        if heading and cat not in HEADING_CATEGORIES:
            continue
        if any(c == cat for c, _ in found):
            continue
        m = rx.search(text)
        if m:
            found.append((cat, m.group(0)))
    if not heading and not found:
        for cat, rxs in COMBINATIONS:
            ms = [rx.search(text) for rx in rxs]
            if all(ms):
                found.append((cat, ms[0].group(0)))
    return found


def paragraphs(text: str):
    """Yield (first_line_number, paragraph_text, is_heading), skipping fenced code blocks."""
    block: list[str] = []
    start = 1
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if s.startswith("#"):
            if block:
                yield start, " ".join(block), False
                block = []
            yield n, s.lstrip("#").strip(), True
            continue
        if s:
            if not block:
                start = n
            block.append(s)
        elif block:
            yield start, " ".join(block), False
            block = []
    if block:
        yield start, " ".join(block), False


def sentences(par: str) -> list[str]:
    return [s.strip() for s in SENTENCE_END.split(par) if s.strip()]


def scan_text(text: str, name: str = "<text>") -> list[dict]:
    found: list[dict] = []
    for line, par, heading in paragraphs(text):
        for s in ([par] if heading else sentences(par)):
            hits = classify(s, heading)
            if hits:
                found.append({"file": name, "line": line, "kind": hits[0][0],
                              "kinds": [k for k, _ in hits], "match": hits[0][1], "sentence": s[:240]})
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    root = Path(a.path)
    if not root.exists():
        print(f"not found: {root}", file=sys.stderr)
        return 2
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES)
    results: list[dict] = []
    skipped: list[str] = []
    for f in files:
        if f.suffix.lower() not in TEXT_SUFFIXES:
            skipped.append(f"{f} (not plain text; extract it first)")
            continue
        try:
            results += scan_text(f.read_text(encoding="utf-8", errors="replace"), str(f))
        except OSError as e:
            skipped.append(f"{f} (could not be read: {e.strerror})")

    if a.json:
        print(json.dumps({"candidates": results, "skipped": skipped, "files_scanned": len(files) - len(skipped)},
                         ensure_ascii=False, indent=2))
        return 0
    if not results:
        print("No candidates. The finder misses meta sentences it has no pattern for, so a clean result is not proof the text is clean.")
    for r in results:
        print(f"{r['file']}:{r['line']}  [{', '.join(r['kinds'])}] '{r['match']}'")
        print(f"    {r['sentence']}")
    for s in skipped:
        print("skipped:", s)
    if results:
        print(f"\n{len(results)} candidate(s). Apply the tests in references/meta-writing.md before cutting any.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
