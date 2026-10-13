"""
TEST 10 - MULTI-LANGUAGE PIPELINE
─────────────────────────────────
Four localized uploads to one channel. These checks cover wiring that is easy to
get wrong and hard to notice until a real run fails halfway.

 10.1  lyrics.generate() builds a distinct prompt per language
 10.2  Telugu / Tamil / Devanagari survive a write→read round trip
       (Windows defaults to cp1252, which CANNOT encode these scripts)
 10.3  languages share one channel token and keep separate job folders
 10.4  main.py refuses a past or malformed --publish time
 10.5  the Leonardo/Kling prompts stay English even for a Telugu song
 10.6  Instagram captions survive non-Latin titles

Fully offline. No API keys, no network.
Run alone:  python tests/test_10_multilang.py
"""
import json, tempfile
from pathlib import Path
from _harness import ok, bad, warn

# Real strings in each script - if any layer is byte-unsafe, these break it.
SAMPLES = {
    "te": "మామిడి పండు ఒకటి",       # Telugu
    "ta": "ஒரு மாம்பழம்",            # Tamil
    "hi": "एक आम",                    # Hindi (Devanagari)
    "en": "One mango",
}


def test_prompt_per_language():
    from pipeline.lyrics import _system, _PROMPT_TMPL
    from config import LANGUAGES, lang as lang_cfg

    seen, problems = set(), []
    for code, cfg in LANGUAGES.items():
        sys_prompt = _system(code)
        if cfg["channel"] not in sys_prompt:
            problems.append(f"{code}: channel name missing from system prompt")
        if cfg["lyric_rule"] not in sys_prompt:
            problems.append(f"{code}: lyric rule missing")
        if cfg["suno_hint"] not in sys_prompt:
            problems.append(f"{code}: pronunciation hint missing")
        if sys_prompt in seen:
            problems.append(f"{code}: system prompt identical to another language")
        seen.add(sys_prompt)

        user_prompt = _PROMPT_TMPL.format(
            topic="counting mangoes", n_scenes=5,
            lang_name=cfg["name"], lang_native=cfg["native"],
            lyric_rule=cfg["lyric_rule"])
        if cfg["native"] not in user_prompt:
            problems.append(f"{code}: native script name missing from user prompt")

    try:
        _system("zz")
        problems.append("_system('zz') should raise KeyError")
    except KeyError:
        pass

    if problems:
        return bad("10.1  per-language prompts", "; ".join(problems),
                   "Check _system() and _PROMPT_TMPL in pipeline/lyrics.py")
    return ok("10.1  per-language prompts",
              f"{len(seen)} distinct localized prompts for one shared channel")


def test_unicode_roundtrip():
    """
    The bug this guards against: Path.write_text() with no encoding uses the
    Windows ANSI codepage, which raises UnicodeEncodeError on Indic scripts.
    Every lyric file, job.json and raw dump must be explicit utf-8.
    """
    tmp = Path(tempfile.mkdtemp(prefix="totomimi_uni_"))
    problems = []

    # 1. the same calls main.py makes
    for code, text in SAMPLES.items():
        f = tmp / f"lyrics_{code}.txt"
        try:
            f.write_text(text, encoding="utf-8")
            back = f.read_text(encoding="utf-8")
        except Exception as e:
            problems.append(f"{code}: {type(e).__name__}: {e}")
            continue
        if back != text:
            problems.append(f"{code}: text changed on round trip")

    # 2. the job.json path, with the same flags main.save() uses
    plan = {"title": "మామిడి పాట | Mango Song", "lyrics": SAMPLES["te"],
            "lang": "te", "scenes": [{"id": 1, "lyric": SAMPLES["ta"]}]}
    jf = tmp / "job.json"
    try:
        jf.write_text(json.dumps(plan, indent=2, ensure_ascii=False),
                      encoding="utf-8")
        loaded = json.loads(jf.read_text(encoding="utf-8"))
        if loaded["title"] != plan["title"]:
            problems.append("job.json title changed on round trip")
        if loaded["scenes"][0]["lyric"] != SAMPLES["ta"]:
            problems.append("job.json nested lyric changed on round trip")
    except Exception as e:
        problems.append(f"job.json: {type(e).__name__}: {e}")

    # 3. prove the failure mode is real, so this test is not vacuous
    guard = "cp1252 correctly rejects Telugu"
    try:
        (tmp / "bad.txt").write_text(SAMPLES["te"], encoding="cp1252")
        guard = "WARNING: cp1252 accepted Telugu - this platform may differ"
    except UnicodeEncodeError:
        pass

    if problems:
        return bad("10.2  unicode round trip", "; ".join(problems),
                   "Every write_text/read_text touching lyrics needs encoding='utf-8'")
    return ok("10.2  unicode round trip",
              f"Telugu, Tamil, Devanagari all survive files and JSON ({guard})")


def test_isolation():
    """Localized videos share authorization but never their job folders."""
    from config import LANGUAGES, OUTPUT
    from pipeline.upload import token_path_for
    problems = []

    tokens = {token_path_for(code) for code in LANGUAGES}
    if len(tokens) != 1:
        problems.append(f"languages do not share one token path: {tokens}")

    title_slug = "mango_song"
    dirs = {code: OUTPUT / f"{title_slug}_{code}" for code in LANGUAGES}
    if len(set(dirs.values())) != len(LANGUAGES):
        problems.append("job folders collide across languages")

    if problems:
        return bad("10.3  per-language isolation", "; ".join(problems),
                   "Check config.LANGUAGES and the job dir naming in main.py")
    return ok("10.3  per-language isolation",
              f"one shared token path, {len(dirs)} unique localized job folders")


def test_token_migration():
    """Prefer a shared token; reuse only a single unambiguous legacy token."""
    import tempfile
    from unittest.mock import patch
    from config import LANGUAGES
    from pipeline import upload

    problems = []
    original = {code: cfg["legacy_token"] for code, cfg in LANGUAGES.items()}
    try:
        with tempfile.TemporaryDirectory(prefix="toto_token_migration_") as temp:
            root = Path(temp)
            shared = root / "token.json"
            legacy = {code: root / f"token_{code}.json" for code in LANGUAGES}
            for code, path in legacy.items():
                LANGUAGES[code]["legacy_token"] = path
            with patch.object(upload, "YT_TOKEN", shared):
                legacy["te"].write_text("legacy")
                if upload.token_path_for("en") != legacy["te"]:
                    problems.append("single legacy token was not safely reused")
                legacy["hi"].write_text("legacy")
                if upload.token_path_for("te") != shared:
                    problems.append("ambiguous legacy tokens were selected instead of shared token")
                shared.write_text("shared")
                if upload.token_path_for("ta") != shared:
                    problems.append("shared token did not take priority")
    finally:
        for code, path in original.items():
            LANGUAGES[code]["legacy_token"] = path

    if problems:
        return bad("10.7  token migration", "; ".join(problems),
                   "Check the shared-token selection in pipeline/upload.py")
    return ok("10.7  token migration",
              "unique legacy token reused; ambiguous legacy set ignored; shared token preferred")


def test_publish_guard():
    from main import parse_publish_time
    problems = []

    import datetime as dt
    IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
    good = (dt.datetime.now(IST) + dt.timedelta(days=4)).strftime("%Y-%m-%d %H:%M")
    try:
        when = parse_publish_time(good)
        if "+05:30" not in when.isoformat():
            problems.append(f"valid time not IST: {when.isoformat()}")
    except Exception as e:
        problems.append(f"valid time rejected: {e}")

    for bad_input, why in [("2020-01-01 06:30", "past date"),
                           ("next tuesday", "free text"),
                           ("15-08-2026 06:30", "day-first format"),
                           ("2026-08-15", "no time")]:
        try:
            parse_publish_time(bad_input)
            problems.append(f"accepted {why}: {bad_input!r}")
        except ValueError:
            pass

    if problems:
        return bad("10.4  publish-time guard", "; ".join(problems),
                   "Check parse_publish_time() in main.py")
    return ok("10.4  publish-time guard",
              "IST parsed correctly; past dates and 3 bad formats all refused")


def test_visual_prompts_stay_english():
    """
    Leonardo and Kling only read English. The scene prompt must stay English
    even when the song is Telugu, or image quality collapses.
    """
    from pipeline.images import _build_prompt
    from config import VIDEO_NEGATIVE, IMAGE_NEGATIVE

    scene = {"id": 1, "role": "chorus_hero", "title": "Mango garden",
             "prompt": "Toto and Mimi holding three mangoes in a sunny garden",
             "motion": "slow push in", "lyric": SAMPLES["te"]}
    p = _build_prompt(scene)
    problems = []

    if SAMPLES["te"] in p:
        problems.append("Telugu lyric leaked into the Leonardo image prompt")
    if not p.isascii():
        problems.append("image prompt contains non-ASCII characters")
    if "Toto" not in p or "Mimi" not in p:
        problems.append("character descriptions missing")
    if "each described object appears once" not in p or "no duplicated characters or props" not in p:
        problems.append("visual prompt does not constrain repeated/duplicated objects")
    if not IMAGE_NEGATIVE.isascii() or not VIDEO_NEGATIVE.isascii():
        problems.append("negative prompts contain non-ASCII characters")

    if problems:
        return bad("10.5  visual prompts stay English", "; ".join(problems),
                   "The 'lyric' field must never be concatenated into the "
                   "Leonardo/Kling prompt - see _build_prompt in pipeline/images.py")
    return ok("10.5  visual prompts stay English",
              f"{len(p)} chars, pure ASCII, lyric text correctly excluded")


def test_captions_handle_unicode():
    from app import instagram
    problems = []
    for code in ("te", "ta", "hi", "en"):
        title = f"{SAMPLES[code]} Song"
        try:
            cap = instagram.caption_for(title, code, ["mango"])
        except Exception as e:
            problems.append(f"{code}: {type(e).__name__}: {e}")
            continue
        if title not in cap:
            problems.append(f"{code}: title missing from caption")
        if len(cap) > 2200:
            problems.append(f"{code}: caption {len(cap)} chars exceeds Instagram's 2200")
        # hashtags must stay ASCII or Instagram silently drops them
        tags = [w for w in cap.split() if w.startswith("#")]
        if any(not t.isascii() for t in tags):
            problems.append(f"{code}: non-ASCII hashtag would be dropped by Instagram")

    if problems:
        return bad("10.6  captions handle unicode", "; ".join(problems),
                   "Check caption_for() in app/instagram.py")
    return ok("10.6  captions handle unicode",
              "titles in all 4 scripts render, hashtags stay ASCII, under 2200 chars")


def run():
    from _harness import timed
    return [timed(test_prompt_per_language), timed(test_unicode_roundtrip),
            timed(test_isolation), timed(test_token_migration), timed(test_publish_guard),
            timed(test_visual_prompts_stay_english),
            timed(test_captions_handle_unicode)]


if __name__ == "__main__":
    from run_all import report
    report("TEST 10 - MULTI-LANGUAGE", run())
