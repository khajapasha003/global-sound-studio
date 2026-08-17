"""
tests/_harness.py
─────────────────
Shared plumbing for every test case.

Rules every test in this folder follows:
  1. It NEVER spends image/video credits. Read-only endpoints only.
  2. It NEVER uploads anything public to YouTube.
  3. It returns Result objects instead of raising, so one broken API
     does not hide the status of the other eight.
"""
import sys, os, time
from dataclasses import dataclass, field
from pathlib import Path

# make `config` and `pipeline` importable when run from tests/
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PASS, FAIL, SKIP, WARN = "PASS", "FAIL", "SKIP", "WARN"


@dataclass
class Result:
    name:   str
    status: str
    detail: str = ""
    fix:    str = ""          # what the operator should do about it
    secs:   float = 0.0


def ok(name, detail="", secs=0.0):
    return Result(name, PASS, detail, "", secs)


def bad(name, detail="", fix="", secs=0.0):
    return Result(name, FAIL, detail, fix, secs)


def skip(name, detail="", fix=""):
    return Result(name, SKIP, detail, fix)


def warn(name, detail="", fix=""):
    return Result(name, WARN, detail, fix)


def timed(fn):
    """Run fn() -> Result and stamp how long it took."""
    t0 = time.time()
    try:
        r = fn()
    except Exception as e:
        r = bad(getattr(fn, "__name__", "test"),
                f"{type(e).__name__}: {e}",
                "Unexpected crash - see traceback above.")
    r.secs = round(time.time() - t0, 2)
    return r


def mask(value: str) -> str:
    """Show a key exists without ever printing it."""
    if not value:
        return "(missing)"
    v = value.strip()
    return f"set, {len(v)} chars, ends ...{v[-4:]}"


def is_placeholder(value: str) -> bool:
    """True if the .env value is still the example text."""
    if not value:
        return True
    v = value.strip()
    return v.endswith("...") or v in ("", "...", "your-key-here")
