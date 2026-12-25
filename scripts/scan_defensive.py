#!/usr/bin/env python3
"""List sentences that look like defensive writing, so they can be read and judged.

Defensive writing is the writer armouring itself: justifying ordinary choices,
disclaiming before anyone objected, stacking hedges, closing every section with a
reflexive caveat. See references/defensive-writing.md for the eight types and the
test to apply to each candidate.

This is a candidate finder, not a verdict. A sentence it lists may be a real
caveat that the reader needs; a defensive sentence it misses will not be listed.
Its precision and recall have not been measured on a labelled corpus, so do not
quote a detection rate. It reads plain text and Markdown. Extract PDF and Office
files first (scripts/extract_untrusted.py).

Usage:
    python scripts/scan_defensive.py <file-or-dir> [--json]

Exit code is always 0 unless the path cannot be read (2).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TYPES = {
    1: "justifying the ordinary",
    2: "pre-emptive disclaimer",
    3: "hedge stacking",
    4: "reflexive closing caveat",
    5: "scope armour",
    6: "mitigation of the mitigation",
    7: "apology or safety wrapper",
    8: "objection answered unasked",
}

PATTERNS: list[tuple[int, str]] = [
    (1, r"\b(?:was|were|is|are) (?:considered|deemed|judged|chosen|selected) (?:as |to be )?(?:appropriate|suitable|ideal|the best|best suited)\b"),
    (1, r"\bbecause (?:it|this) (?:is|was) (?:cost[- ]effective|easy to (?:administer|use|conduct)|quick|inexpensive)\b"),
    (1, r"\bcost[- ]effective,? (?:easy|quick)\b"),
    (1, r"\bcan be completed within the available\b"),
    (2, r"\bit (?:should|must) be (?:noted|acknowledged|emphasi[sz]ed|stressed|borne in mind) that\b"),
    (2, r"\bit(?: is|'s) (?:worth|important) (?:noting|to note|to acknowledge|to stress|to emphasi[sz]e)\b"),
    (2, r"\b(?:does|did|do) not (?:necessarily )?(?:prove|imply|establish)\b"),
    (2, r"\bthis is not to say\b"),
    (2, r"\bit would be (?:wrong|incorrect|misleading|premature) to\b"),
    (2, r"\bwithout (?:claiming|suggesting|implying)\b"),
    (2, r"\bnot to be overstated\b"),
    (2, r"\bthe (?:researcher|writer|author|investigator)s? (?:acknowledges?|is aware|are aware|recogni[sz]es?|admits?|concedes?) that\b"),
    (2, r"\bno claim is (?:being )?made\b"),
    (2, r"\bthis does not mean (?:that )?(?:the|all|every|these|this)\b"),
    (2, r"\bthe aim (?:here )?is not to\b"),
    (1, r"\b(?:great |every |due )?(?:care|effort) was (?:taken|made) to\b"),
    (1, r"\bevery effort was made\b"),
    (3, r"\b(?:may|might|could|can) (?:potentially|possibly|perhaps|conceivably)\b"),
    (3, r"\b(?:potentially|possibly|perhaps) (?:may|might|could)\b"),
    (4, r"\b(?:further|more) (?:research|studies|work|investigation) (?:is|are) (?:needed|required|warranted)\b"),
    (4, r"\b(?:should|must) be (?:interpreted|treated|viewed) (?:with|cautiously)\b"),
    (4, r"\bdespite (?:these|this|the) (?:limitations?|shortcomings?|weaknesses)\b"),
    (5, r"\bwhile (?:not|by no means) (?:exhaustive|comprehensive|complete)\b"),
    (5, r"\b(?:list|review|analysis|summary|overview) is not (?:exhaustive|comprehensive|complete)\b"),
    (5, r"\bof course,? this is (?:only|just|merely) (?:one|a)\b"),
    (6, r"\b(?:cannot|can not|does not|do not|could not) (?:completely |fully |entirely )?(?:eliminate|remove|eradicate|rule out)\b"),
    (7, r"\bI(?:'m| am) not (?:a |an )?(?:medical|legal|financial|professional|expert|doctor|lawyer)\b"),
    (7, r"\bplease consult (?:a|an|your) (?:professional|doctor|lawyer|expert|physician)\b"),
    (7, r"\bI cannot guarantee\b"),
    (7, r"\b(?:I apologi[sz]e|sorry for)\b"),
    (8, r"\b(?:one might argue|it could be argued|some (?:may|might) (?:argue|object|say)|critics (?:may|might|could) (?:say|argue))\b"),
]
COMPILED = [(t, re.compile(p, re.I)) for t, p in PATTERNS]
MODALS = re.compile(r"\b(?:may|might|could|possibly|potentially|perhaps)\b", re.I)
TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".rst", ".text"}


def paragraphs(text: str):
    """Yield (first_line_number, paragraph_text), skipping fenced code blocks."""
    block: list[str] = []
    start = 1
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if line.strip():
            if not block:
                start = n
            block.append(line.strip())
        elif block:
            yield start, " ".join(block)
            block = []
    if block:
        yield start, " ".join(block)


def sentences(par: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“(])", par) if s]


NORMALIZE = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
                           "\u2013": "-", "\u2014": "-", "\u2011": "-", "\u00a0": " "})


def scan_text(text: str, name: str = "<text>") -> list[dict]:
    found: list[dict] = []
    # curly apostrophes and dash styles must not hide a match ("I\u2019m not a lawyer")
    text = text.translate(NORMALIZE)
    for line, par in paragraphs(text):
        if par.startswith("#"):
            continue
        for s in sentences(par):
            for typ, rx in COMPILED:
                m = rx.search(s)
                if m:
                    found.append({"file": name, "line": line, "type": typ, "label": TYPES[typ], "match": m.group(0), "sentence": s[:240]})
                    break
        stack = MODALS.findall(par)
        if len(stack) >= 4:
            found.append({"file": name, "line": line, "type": 3, "label": TYPES[3], "match": f"{len(stack)} hedging words in one paragraph", "sentence": par[:240]})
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
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.suffix.lower() in TEXT_SUFFIXES)
    results: list[dict] = []
    skipped: list[str] = []
    for f in files:
        if f.suffix.lower() not in TEXT_SUFFIXES and root.is_file():
            skipped.append(f"{f} (not plain text; extract it first)")
            continue
        results += scan_text(f.read_text(encoding="utf-8", errors="replace"), str(f))

    if a.json:
        print(json.dumps({"candidates": results, "skipped": skipped, "files_scanned": len(files) - len(skipped)}, ensure_ascii=False, indent=2))
        return 0
    if not results:
        print("No candidates. The finder misses defensive sentences it has no pattern for, so a clean result is not proof the text is clean.")
    for r in results:
        print(f"{r['file']}:{r['line']}  [{r['type']}] {r['label']}: '{r['match']}'")
        print(f"    {r['sentence']}")
    for s in skipped:
        print("skipped:", s)
    if results:
        print(f"\n{len(results)} candidate(s). Apply the two-question test in references/defensive-writing.md before cutting any.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
