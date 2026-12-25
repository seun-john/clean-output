#!/usr/bin/env python3
"""The meta-writing candidate finder lists thesis meta writing and stays quiet on ordinary prose.

The sentence corpus (tests/meta_corpus.json) is shared with workguard and
academic-workflow. Every 'positive' sentence must be listed and no 'negative'
sentence may be. Add the sentence behind every new miss or false alarm.

Run:  python tests/test_meta.py     (exit 0 on success)
      python -m pytest tests/test_meta.py
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("scan_meta", ROOT / "scripts" / "scan_meta.py")
scan = importlib.util.module_from_spec(spec)
sys.modules["scan_meta"] = scan
spec.loader.exec_module(scan)

CORPUS = json.loads((ROOT / "tests" / "meta_corpus.json").read_text(encoding="utf-8"))


def test_corpus_positives_are_listed():
    missed = [s for group in CORPUS["positive"].values() for s in group if not scan.classify(s)]
    assert not missed, f"{len(missed)} not listed, e.g. {missed[:3]}"


def test_corpus_negatives_are_quiet():
    wrong = [(s, scan.classify(s)) for group in CORPUS["negative"].values() for s in group if scan.classify(s)]
    assert not wrong, f"{len(wrong)} wrongly listed, e.g. {wrong[:3]}"


def test_each_kind_has_an_example():
    examples = {
        "section announcement": "This chapter presents the background to the study.",
        "cross-reference": "As stated in Chapter One, attendance is low.",
        "search methods": "The literature search was conducted in PubMed, Google Scholar and AJOL.",
        "sources read": "Only the abstracts of three studies were available.",
        "review caveat": "This review is not exhaustive.",
        "defensive note": "It is important to note that the sample was small.",
        "process narration": "To avoid repetition, the figures are not restated.",
        "revision history": "In this revised version, the objectives were reworded.",
        "assistant phrasing": "Here is the revised paragraph:",
        "placeholder": "Attendance was low [citation needed].",
    }
    for kind, sentence in examples.items():
        kinds = [k for k, _ in scan.classify(sentence)]
        assert kind in kinds, f"{kind} not found in: {sentence} -> {kinds}"


def test_house_style_sentences_are_quiet():
    for s in ["Findings from Table 4.1 showed that 153 (37.6%) respondents named a virus.",
              "A cross-sectional design with multistage sampling was used to select respondents.",
              "Revenue grew 12%, per management's unaudited Q3 forecast."]:
        assert not scan.classify(s), s


def test_curly_quotes_do_not_hide_a_match():
    assert scan.classify("It’s worth noting that attendance fell.")


def test_headings_only_get_heading_kinds():
    assert not scan.scan_text("## Chapter Two Literature Review")
    assert scan.scan_text("## [Insert title here]")


def test_line_numbers_and_code_fences():
    text = "Attendance fell by 12%.\n\n```\nThis chapter presents code.\n```\n\nThis chapter presents the findings."
    assert [f["line"] for f in scan.scan_text(text)] == [7]


def test_cli_exit_codes_and_directory():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a.md"
        p.write_text("Only the abstract of this study was available.\n", encoding="utf-8")
        ok = subprocess.run([sys.executable, str(ROOT / "scripts" / "scan_meta.py"), d],
                            capture_output=True, text=True, encoding="utf-8")
        assert ok.returncode == 0 and "sources read" in ok.stdout, ok.stdout
        js = subprocess.run([sys.executable, str(ROOT / "scripts" / "scan_meta.py"), str(p), "--json"],
                            capture_output=True, text=True, encoding="utf-8")
        assert json.loads(js.stdout)["candidates"][0]["kind"] == "sources read"
        missing = subprocess.run([sys.executable, str(ROOT / "scripts" / "scan_meta.py"), str(Path(d) / "nope.md")],
                                 capture_output=True, text=True)
        assert missing.returncode == 2


def test_pattern_file_matches_the_shared_copy_format():
    data = json.loads((ROOT / "scripts" / "meta_patterns.json").read_text(encoding="utf-8"))
    assert data["version"] == 1 and "placeholder" in data["heading_categories"]


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                failed += 1
                print("FAIL", name, e)
    sys.exit(1 if failed else 0)
