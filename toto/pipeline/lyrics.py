"""
pipeline/lyrics.py
──────────────────
Step 1: Use Claude to generate Telugu+English song lyrics and a scene plan.

Returns a plan dict with keys:
  title, youtube_title, description, tags,
  lyrics, suno_style, scenes
"""
import json, re, sys
from config import (ANTHROPIC_API_KEY, CLAUDE_MODEL, DEFAULT_LANG,
                    GEMINI_TEXT_MODEL, resolved_provider,
                    TOTO, MIMI, STYLE_SUFFIX, SUNO_STYLE, lang as lang_cfg)

_CLIENT = None

def _client():
    global _CLIENT
    if _CLIENT is None:
        if not ANTHROPIC_API_KEY:
            sys.exit("ERROR: no lyrics provider: set GEMINI_API_KEY (or ANTHROPIC_API_KEY) in toto.env")
        import anthropic
        _CLIENT = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _CLIENT


def _system(lang_code: str) -> str:
    """
    System prompt for one language. The lyric rule and pronunciation hint
    change while the characters, visual style, and musical arrangement stay
    identical across all four localized versions.
    """
    cfg = lang_cfg(lang_code)
    return f"""
You are a creative director for "{cfg['channel']}", a kids YouTube channel.

Characters (identical in every language):
  Toto: {TOTO}
  Mimi: {MIMI}

STRICT CHARACTER RULES:
- ONLY Toto and Mimi are in this show. NEVER add extra characters, background animals, pets, fantasy creatures, or cartoon monsters.
- Every scene must depict Toto and Mimi together as the sole focal characters.

Visual style: {STYLE_SUFFIX}

Music style: {SUNO_STYLE}, {cfg['suno_hint']}

Language rule: {cfg['lyric_rule']}

Always respond with a single valid JSON object - no markdown fences, no extra text.
""".strip()


_PROMPT_TMPL = """
Create a complete production package for a children's educational song about: "{topic}"

Target language: {lang_name} ({lang_native})

The song must:
- {lyric_rule}
- Follow preschool psychology (ChuChu TV & Cocomelon standard): high-retention melodic hooks, repetitive call-and-response, joyful upbeat rhythm, and positive encouragement
- Have {n_scenes} distinct visual scenes numbered 1..{n_scenes}
- Include exactly ONE scene with role "chorus_hero" (the most energetic, viral dancing chorus moment)
- Be tailored for 2-5 year olds with simple, memorable phonetics and clear rhymes
- Run approximately 2-3 minutes

The scene "prompt" and "motion" fields must stay in ENGLISH regardless of the
song language - they are fed to image and video models that only read English.
The "lyric" field carries the actual {lang_name} words for that scene.
Each scene's lyric must quote one contiguous part of the song exactly; do not
paraphrase, reorder, or invent lyric words. Match the scene action and setting
to the literal meaning of that lyric, with one obvious action a small child can
recognise immediately. 

CRITICAL VISUAL COMPOSITION RULES:
1. SAFE FRAMING: In every scene prompt, explicitly describe Toto and Mimi in the central 70% of the widescreen frame with comfortable breathing room from the left and right borders. Characters must NEVER touch or bleed off the frame borders, ensuring they never get cut off on mobile phone screens or vertical shorts.
2. STRICT SINGULARITY: Exactly ONE Toto kitten boy and exactly ONE Mimi bunny girl. Show each named prop/object exactly once. Never create duplicate characters, cloned twins, floating items, or extra copies of props. Background must remain clean, vibrant, and uncluttered.
3. The motion must gently animate that exact action without changing character designs, adding characters, or causing objects to morph or multiply.

Return JSON with exactly these keys:
{{
  "title":         "Short catchy title | {lang_name} subtitle",
  "youtube_title": "Full YouTube SEO title (max 100 chars)",
  "description":   "YouTube description (2-3 paragraphs, keywords, timestamps placeholder)",
  "tags":          ["tag1", "tag2", ...],
  "lyrics":        "Full song lyrics with section labels [Verse 1], [Chorus], etc.",
  "suno_style":    "One-line music style prompt (instruments + mood + BPM)",
  "scenes": [
    {{
      "id":     1,
      "role":   "intro|verse|chorus_hero|bridge|outro",
      "title":  "Short scene title",
      "prompt": "Detailed image prompt (include both characters, environment, action)",
      "motion": "Short camera motion (e.g. slow zoom in, pan left) + character action",
      "lyric":  "The lyric line(s) sung during this scene"
    }}
  ]
}}
"""


def _claude(prompt: str, lang: str, cfg: dict) -> str:
    print(f"   Calling Claude ({CLAUDE_MODEL}) for {cfg['name']}...")
    # max_tokens covers thinking + the JSON reply, so leave generous headroom:
    # a tight cap truncates the scene plan mid-object and json.loads() fails.
    msg = _client().messages.create(
        model=CLAUDE_MODEL,
        max_tokens=16000,
        system=_system(lang),
        messages=[{"role": "user", "content": prompt}],
    )
    if msg.stop_reason == "refusal":
        raise RuntimeError("Claude declined this topic - try rewording it.")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError("Reply hit max_tokens and the JSON is truncated. "
                           "Lower --scenes or raise max_tokens.")
    # content can hold thinking blocks before the text block - never index [0]
    return next((b.text for b in msg.content if b.type == "text"), "").strip()


def generate(topic: str, n_scenes: int = 11, lang: str = DEFAULT_LANG) -> dict:
    """
    Call the lyrics model (Gemini or Claude) and return the plan for ONE language.

    Each language is a separate channel with its own song, so this is called
    once per language. The scene prompts come back in English on purpose -
    image and motion models only read English - while the lyrics are in the target
    language.
    """
    cfg = lang_cfg(lang)
    prompt = _PROMPT_TMPL.format(
        topic=topic, n_scenes=n_scenes,
        lang_name=cfg["name"], lang_native=cfg["native"],
        lyric_rule=cfg["lyric_rule"],
    )
    if resolved_provider("llm") == "gemini":
        from pipeline import gemini
        print(f"   Calling Gemini ({GEMINI_TEXT_MODEL}) for {cfg['name']}...")
        try:
            raw = gemini.plan_json(_system(lang), prompt).strip()
        except Exception as e:
            if ANTHROPIC_API_KEY:
                print(f"   Gemini plan failed ({e}); falling back to Claude...")
                raw = _claude(prompt, lang, cfg)
            else:
                raise
    else:
        raw = _claude(prompt, lang, cfg)

    # Strip markdown fences if the model wraps the JSON in ```json
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        plan = json.loads(raw)
    except json.JSONDecodeError as e:
        from config import OUTPUT
        # per-language filename so four parallel runs do not overwrite each
        # other's evidence, and utf-8 because the reply contains Telugu /
        # Tamil / Devanagari text that Windows' default cp1252 cannot encode
        dump = OUTPUT / f"last_lyrics_raw_{lang}.txt"
        dump.write_text(raw, encoding="utf-8")
        print(f"   [WARN] JSON parse failed: {e}")
        print(f"   Raw response saved to {dump}")
        raise

    # Validate required keys
    required = {"title", "youtube_title", "description", "tags",
                "lyrics", "suno_style", "scenes"}
    missing = required - plan.keys()
    if missing:
        raise ValueError(f"Plan is missing keys: {missing}")

    if not any(s.get("role") == "chorus_hero" for s in plan["scenes"]):
        print("   [WARN] No chorus_hero scene found - promoting first chorus scene.")
        for s in plan["scenes"]:
            if "chorus" in s.get("role", ""):
                s["role"] = "chorus_hero"
                break
        else:
            plan["scenes"][len(plan["scenes"]) // 2]["role"] = "chorus_hero"

    # main.py picks the hero scene with next(...) and would raise StopIteration
    # if the promotion above ever failed to land one.
    if not any(s.get("role") == "chorus_hero" for s in plan["scenes"]):
        raise ValueError("No chorus_hero scene could be assigned - "
                         "the thumbnail step needs exactly one.")

    plan["lang"] = lang          # downstream steps must know which channel this is
    return plan
