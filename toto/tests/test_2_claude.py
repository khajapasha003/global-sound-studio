"""
TEST 2 - CLAUDE (Anthropic)  --  pipeline step 1, lyrics + scene plan
────────────────────────────────────────────────────────────────────
Three checks:
  2.1  the configured model ID is alive (a retired ID returns 404)
  2.2  a tiny live call succeeds and we can read the text back
  2.3  the model returns valid JSON in the exact shape lyrics.py expects

Cost: a few hundred tokens. Fractions of a rupee.
Run alone:  python tests/test_2_claude.py
"""
import json
from _harness import ok, bad, skip, is_placeholder


def _client():
    import anthropic
    from config import ANTHROPIC_API_KEY
    if is_placeholder(ANTHROPIC_API_KEY):
        return None
    return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def test_model_id_alive():
    """A retired model ID (e.g. claude-3-5-sonnet-20241022) 404s here."""
    import anthropic
    from config import CLAUDE_MODEL
    c = _client()
    if c is None:
        return skip("2.1  model ID alive", "ANTHROPIC_API_KEY not set")
    try:
        m = c.models.retrieve(CLAUDE_MODEL)
        return ok("2.1  model ID alive",
                  f"{m.id} ({m.display_name}), context {m.max_input_tokens:,} tok")
    except anthropic.NotFoundError:
        return bad("2.1  model ID alive",
                   f"'{CLAUDE_MODEL}' returns 404 - retired or misspelled",
                   "Set CLAUDE_MODEL in config.py to a current ID, e.g. claude-opus-5")
    except anthropic.AuthenticationError:
        return bad("2.1  model ID alive", "401 - ANTHROPIC_API_KEY rejected",
                   "Re-copy the key from console.anthropic.com into .env")


def test_live_call():
    """Smallest possible real request - proves auth + network + billing."""
    import anthropic
    from config import CLAUDE_MODEL
    c = _client()
    if c is None:
        return skip("2.2  live message call", "ANTHROPIC_API_KEY not set")
    try:
        r = c.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=16,
            messages=[{"role": "user", "content": "Reply with the single word: READY"}],
        )
    except anthropic.AuthenticationError:
        return bad("2.2  live message call", "401 - key rejected",
                   "Check ANTHROPIC_API_KEY in .env")
    except anthropic.RateLimitError:
        return bad("2.2  live message call", "429 - rate limited",
                   "Wait and retry, or check your usage tier")
    except anthropic.APIStatusError as e:
        return bad("2.2  live message call", f"HTTP {e.status_code}: {e.message}",
                   "See the error above")

    if r.stop_reason == "refusal":
        return bad("2.2  live message call", "model refused the request",
                   "Unexpected for a hello-world prompt; report it")
    text = next((b.text for b in r.content if b.type == "text"), "")
    return ok("2.2  live message call",
              f"replied {text.strip()!r}; "
              f"in={r.usage.input_tokens} out={r.usage.output_tokens} tokens")


def test_json_scene_plan():
    """
    The real contract: lyrics.generate() parses the reply as JSON and requires
    7 keys plus exactly one chorus_hero scene. Tested here with 2 scenes so it
    stays cheap.
    """
    import anthropic
    from config import CLAUDE_MODEL
    c = _client()
    if c is None:
        return skip("2.3  JSON scene plan", "ANTHROPIC_API_KEY not set")

    required = {"title", "youtube_title", "description", "tags",
                "lyrics", "suno_style", "scenes"}
    prompt = (
        'Return ONLY a JSON object, no markdown fences, with exactly these keys: '
        'title, youtube_title, description, tags (array), lyrics, suno_style, '
        'scenes (array of 2 objects each having id, role, title, prompt, motion, lyric). '
        'Exactly one scene must have role "chorus_hero". '
        'Topic: counting mangoes 1 to 3, Telugu+English kids song. Keep every string short.'
    )
    try:
        r = c.messages.create(
            model=CLAUDE_MODEL, max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIStatusError as e:
        return bad("2.3  JSON scene plan", f"HTTP {e.status_code}: {e.message}", "")

    raw = next((b.text for b in r.content if b.type == "text"), "").strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError as e:
        return bad("2.3  JSON scene plan", f"reply was not valid JSON: {e}",
                   "lyrics.py strips ``` fences already; if this keeps failing, "
                   "tighten _PROMPT_TMPL or use output_config.format for a hard schema.")

    missing = required - plan.keys()
    if missing:
        return bad("2.3  JSON scene plan", f"missing keys: {sorted(missing)}",
                   "lyrics.generate() raises ValueError on this - tighten the prompt")
    heroes = [s for s in plan.get("scenes", []) if s.get("role") == "chorus_hero"]
    if len(heroes) != 1:
        return bad("2.3  JSON scene plan",
                   f"expected 1 chorus_hero scene, got {len(heroes)}",
                   "main.py does next(s for s in scenes if role=='chorus_hero') "
                   "for the thumbnail - zero heroes would crash it (lyrics.py "
                   "has a fallback, main.py does not).")
    return ok("2.3  JSON scene plan",
              f"valid JSON, all 7 keys, {len(plan['scenes'])} scenes, 1 chorus_hero")


def run():
    from _harness import timed
    return [timed(test_model_id_alive), timed(test_live_call), timed(test_json_scene_plan)]


if __name__ == "__main__":
    from run_all import report
    report("TEST 2 - CLAUDE", run())
