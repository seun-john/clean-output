#!/usr/bin/env python3
"""The HTTP server keeps its secret out of logs and warns about weak secrets.

Run:  python tests/test_server_security.py     (exit 0 on success)
      python -m pytest tests/test_server_security.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("clean_output_server", ROOT / "mcp" / "server.py")
server = importlib.util.module_from_spec(spec)
sys.modules["clean_output_server"] = server
spec.loader.exec_module(server)


def test_key_in_url_is_redacted_from_log_lines():
    line = '"POST /mcp?key=abcdef0123456789abcdef HTTP/1.1" 200 -'
    out = server._redact(line)
    assert "abcdef0123456789" not in out and "key=[redacted]" in out
    assert server._redact('"POST /mcp?a=1&KEY=zzz HTTP/1.1"').count("zzz") == 0
    assert server._redact('"GET /health HTTP/1.1" 200 -') == '"GET /health HTTP/1.1" 200 -'


def test_weak_or_missing_secret_is_warned_about():
    assert "unauthenticated" in server._secret_warning(None)
    assert "placeholder" in server._secret_warning("changeme")
    assert "short" in server._secret_warning("abc123")
    assert server._secret_warning("0123456789abcdef0123456789abcdef") is None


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
