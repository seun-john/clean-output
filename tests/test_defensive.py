#!/usr/bin/env python3
"""The defensive-writing candidate finder lists what it should and stays quiet on clean text.

These cases check that the patterns work. They are not an estimate of detection
rate: the finder is a candidate lister, and its precision and recall have not
been measured on an independent labelled corpus.

Run:  python tests/test_defensive.py     (exit 0 on success)
      python -m pytest tests/test_defensive.py
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("scan_defensive", ROOT / "scripts" / "scan_defensive.py")
scan = importlib.util.module_from_spec(spec)
sys.modules["scan_defensive"] = scan
spec.loader.exec_module(scan)

POSITIVE = {
    1: "The cross-sectional design was considered appropriate because it is cost effective and easy to administer.",
    2: "It should be noted that this does not prove that attendance caused the fall.",
    3: "This may potentially suggest that the design is limited.",
    4: "However, further research is needed.",
    5: "While not exhaustive, this list covers the main points.",
    6: "Standard recall periods were used. However, this cannot eliminate recall bias entirely.",
    7: "Please consult a professional before acting on this.",
    8: "One might argue that the sample is small.",
}

CLEAN = [
    "A cross-sectional design was used to measure exposure and outcome at one point in time.",
    "Intake was self-reported, which probably underestimates consumption.",
    "Attendance fell by 12% after the change.",
    "No study followed participants beyond 12 weeks.",
    "The interval spans 1, so the effect is not distinguishable from no effect.",
    "This document is not legal advice.",
    "Revenue grew 12%, per management's unaudited Q3 forecast.",
]


def _types(text: str) -> set[int]:
    return {f["type"] for f in scan.scan_text(text)}


def test_each_type_is_listed():
    for typ, sentence in POSITIVE.items():
        assert typ in _types(sentence), f"type {typ} not listed for: {sentence}"


def test_clean_sentences_are_quiet():
    for sentence in CLEAN:
        assert not scan.scan_text(sentence), f"unexpected candidate: {sentence}"


THESIS_DEFENSIVE = [
    "The researcher acknowledges that the sample may not represent all pregnant women in Oyo State.",
    "This does not mean that the findings apply to all Nigerian women.",
    "No claim is made here that attendance caused the fall.",
    "The aim here is not to criticise health workers.",
    "Care was taken to include only peer-reviewed sources.",
]


def test_thesis_defensive_sentences_are_listed():
    # these passed before December 2026
    for sentence in THESIS_DEFENSIVE:
        assert scan.scan_text(sentence), f"not listed: {sentence}"


def test_curly_apostrophes_do_not_hide_a_match():
    assert scan.scan_text("I\u2019m not a lawyer, but the clause looks standard.")
    assert scan.scan_text("It\u2019s worth noting that attendance fell.")


def test_hedge_stack_by_paragraph():
    text = "The effect may be small. It might reflect bias, and it could change, perhaps with a larger sample."
    assert any(f["type"] == 3 and "hedging words" in f["match"] for f in scan.scan_text(text))


def test_line_numbers_and_code_fences():
    text = "Intro line about shipping volumes.\n\n```\nIt should be noted that this is code.\n```\n\nIt should be noted that this is prose."
    found = scan.scan_text(text)
    assert [f["line"] for f in found] == [7], found


def test_headings_are_skipped():
    assert not scan.scan_text("# It should be noted that headings are skipped")


def test_cli_exit_codes_and_directory():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a.md"
        p.write_text("It should be noted that this does not prove causation.\n", encoding="utf-8")
        ok = subprocess.run([sys.executable, str(ROOT / "scripts" / "scan_defensive.py"), d], capture_output=True, text=True, encoding="utf-8")
        assert ok.returncode == 0 and "pre-emptive disclaimer" in ok.stdout
        missing = subprocess.run([sys.executable, str(ROOT / "scripts" / "scan_defensive.py"), str(Path(d) / "nope.md")], capture_output=True, text=True)
        assert missing.returncode == 2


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
