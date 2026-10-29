"""
TOTO & MIMI - API TEST RUNNER
─────────────────────────────
Runs every test case and prints one status table, so you can see in ~30 seconds
which of the 9 pipeline steps are ready and which are still blocked.

    python tests/run_all.py                 # everything safe (default)
    python tests/run_all.py --unit          # deploy gate: offline suites only
    python tests/run_all.py --offline       # no network at all (tests 1, 7, 8)
    python tests/run_all.py --only claude   # one API only
    python tests/run_all.py --send          # also post a real Telegram test message
    python tests/run_all.py --auth          # allow the one-time YouTube browser consent

Exit code 0 = nothing failed. Exit code 1 = at least one FAIL.
"""
import sys
from pathlib import Path

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from _harness import PASS, FAIL, SKIP, WARN, ROOT  # noqa: E402

MARK = {PASS: "[ PASS ]", FAIL: "[ FAIL ]", SKIP: "[ skip ]", WARN: "[ WARN ]"}

SUITES = [
    ("setup",    "test_1_setup",    "Setup / pre-flight",       False),
    ("claude",   "test_2_claude",   "Claude - lyrics + plan",    True),
    ("leonardo", "test_3_leonardo", "Leonardo - scene images",   True),
    ("kling",    "test_4_kling",    "Kling - video clips",       True),
    ("telegram", "test_5_telegram", "Telegram - approval gate",  True),
    ("youtube",  "test_6_youtube",  "YouTube - upload/schedule", True),
    ("timing",   "test_7_timing",   "Timing map (core fix)",     False),
    ("render",   "test_8_render",   "Render chain (ffmpeg)",     False),
    ("dashboard","test_9_dashboard","Dashboard + DB + Instagram", False),
    ("multilang","test_10_multilang","Multi-language pipeline",   False),
    ("auth",     "test_11_auth",    "Auth - login/logout/2FA",   False),
    ("authz",    "test_12_authz",   "Authorization - roles",     False),
    ("providers","test_13_providers","Providers - Gemini + Ken Burns", False),
    ("autopilot","test_14_autopilot","Autopilot + Telegram gateway",   False),
    ("veo",      "test_15_veo",     "Veo animated shots (line-synced)", False),
    ("quality",  "test_16_quality", "Quality gates and spend guard",    False),
]

# The offline suites, i.e. everything that must be green before any deploy.
UNIT = {"setup", "timing", "render", "dashboard", "multilang", "auth", "authz", "providers", "autopilot",
        "veo", "quality"}


def report(title, results):
    """Print one suite's results. Also used when a test file is run directly."""
    print()
    print("=" * 78)
    print(f"  {title}")
    print("=" * 78)
    for r in results:
        secs = f"{r.secs:>5.2f}s" if r.secs else "      "
        print(f"{MARK[r.status]} {secs}  {r.name}")
        if r.detail:
            print(f"                   {r.detail}")
        if r.fix and r.status in (FAIL, SKIP, WARN):
            print(f"                   FIX: {r.fix}")
    return results


def main():
    args = sys.argv[1:]
    unit = "--unit" in args
    offline = "--offline" in args or unit
    send = "--send" in args
    auth = "--auth" in args
    only = None
    if "--only" in args:
        i = args.index("--only")
        if i + 1 < len(args):
            only = args[i + 1].lower()

    print("\nToto & Mimi production bot - API test suite")
    print(f"project: {ROOT}")
    mode = []
    if unit:    mode.append("unit (deploy gate)")
    elif offline: mode.append("offline")
    if send:    mode.append("telegram-send")
    if auth:    mode.append("youtube-auth")
    if only:    mode.append(f"only={only}")
    print(f"mode:    {', '.join(mode) if mode else 'default (safe, no credits spent)'}")

    all_results = []
    for key, module_name, title, needs_net in SUITES:
        if only and key != only:
            continue
        if unit and key not in UNIT:
            continue
        if offline and needs_net:
            continue
        try:
            mod = __import__(module_name)
        except Exception as e:
            print(f"\n[ FAIL ] could not import {module_name}: {type(e).__name__}: {e}")
            all_results.append(("import", FAIL))
            continue

        try:
            if key == "telegram":
                results = mod.run(send=send)
            elif key == "youtube":
                results = mod.run(allow_browser=auth)
            else:
                results = mod.run()
        except Exception as e:
            print(f"\n[ FAIL ] {title} crashed: {type(e).__name__}: {e}")
            all_results.append((title, FAIL))
            continue

        report(f"{title}", results)
        all_results += [(r.name, r.status) for r in results]

    # ── summary ──────────────────────────────────────────────────────────
    counts = {PASS: 0, FAIL: 0, SKIP: 0, WARN: 0}
    for _, status in all_results:
        counts[status] = counts.get(status, 0) + 1

    print()
    print("=" * 78)
    print("  SUMMARY")
    print("=" * 78)
    print(f"  passed {counts[PASS]}   failed {counts[FAIL]}   "
          f"warnings {counts[WARN]}   skipped {counts[SKIP]}")

    failed = [n for n, s in all_results if s == FAIL]
    if failed:
        print("\n  BLOCKED - fix these first:")
        for n in failed:
            print(f"    - {n}")
    skipped = [n for n, s in all_results if s == SKIP]
    if skipped:
        print("\n  not tested yet (usually a missing key or an opt-in flag):")
        for n in skipped:
            print(f"    - {n}")

    if failed:
        print("\n  Pipeline is NOT ready to run.")
    elif skipped:
        print("\n  Nothing failed, but some checks never ran (see above).")
        print("  Fill in the missing keys, then re-run this suite.")
    elif counts[PASS]:
        print("\n  Every check passed. Next step:")
        print("    python main.py --topic \"counting mangoes 1 to 10\" --dry-run")
    print()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
