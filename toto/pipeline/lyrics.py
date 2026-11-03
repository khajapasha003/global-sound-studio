"""
pipeline/lyrics.py
──────────────────
Step 1: Use Claude to generate Telugu+English song lyrics and a scene plan.

Returns a plan dict with keys:
  title, youtube_title, description, tags,
  lyrics, suno_style, scenes
"""
import json, re, sys
import config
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
- Use preschool-friendly writing: catchy melodic hooks, repetitive call-and-response, joyful rhythm, and positive encouragement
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



def _fallback_plan(topic: str, n_scenes: int = 11, lang: str = DEFAULT_LANG) -> dict:
    """100% Free offline fallback plan generator for preschool educational songs."""
    cfg = lang_cfg(lang)
    clean_topic = topic.strip().title()

    lyrics_by_lang = {
        "te": [
            "[Intro]\nరండి రండి పిల్లలు, సరదాగా నేర్చుకుందాం!\nCome on little friends, let us sing and dance!",
            "[Verse 1]\nఒకటి రెండు మూడు, మామిడి పండ్ల లెక్క!\nOne two three, counting under the tree!\nనాలుగు ఐదు ఆరు, తోటో మిమి తో కలిసి!\nFour five six, doing joyful little tricks!",
            "[Chorus]\nతోటో మరియు మిమి పాట, అందరికీ ఎంతో ఇష్టం!\nClapping hands together, jumping in the sun!\nఆటల పాటల వేళ, సరదాగా నవ్వుకుందాం!\nLearning every number, having so much fun!",
            "[Verse 2]\nఏడు ఎనిమిది తొమ్మిది, లెక్కలు ఎంతో సులభం!\nSeven eight nine, feeling super fine!\nపది దాకా లెక్కపెట్టి, చప్పట్లు కొడదాం!\nCounting up to ten, let us do it once again!",
            "[Chorus]\nతోటో మరియు మిమి పాట, అందరికీ ఎంతో ఇష్టం!\nClapping hands together, jumping in the sun!\nఆటల పాటల వేళ, సరదాగా నవ్వుకుందాం!\nLearning every number, having so much fun!",
            "[Outro]\nఅందరం ఎంతో బాగా నేర్చుకున్నాం, శభాష్!\nGood job everyone, hip hip hooray!\nమళ్ళీ కలుద్దాం పిల్లలు, బాయ్ బాయ్ బాయ్!\nSee you very soon, have a wonderful day!",
        ],
        "hi": [
            "[Intro]\nआओ प्यारे बच्चों, मिलकर गायें और सीखें!\nCome on little friends, let us sing and dance!",
            "[Verse 1]\nएक दो तीन, मिलकर करें गिनती!\nOne two three, counting under the tree!\nचार पाँच छह, तोतो और मिमी के संग!\nFour five six, joyful colours and bright tricks!",
            "[Chorus]\nतोतो और मिमी का प्यारा गीत, बच्चों का मनपसंद!\nClapping hands together, jumping in the sun!\nहँसते-गाते सीखें हम, खुशियों का है मेला!\nLearning every number, having so much fun!",
            "[Verse 2]\nसात आठ नौ, कितनी मीठी बातें!\nSeven eight nine, feeling super fine!\nदस तक गिनकर ताली बजाओ!\nCounting up to ten, let us do it once again!",
            "[Chorus]\nतोतो और मिमी का प्यारा गीत, बच्चों का मनपसंद!\nClapping hands together, jumping in the sun!\nहँसते-गाते सीखें हम, खुशियों का है मेला!\nLearning every number, having so much fun!",
            "[Outro]\nशाबाश बच्चों, सबने खूब सीखा!\nGood job everyone, hip hip hooray!\nफिर मिलेंगे जल्दी ही, बाय बाय बाय!\nSee you very soon, have a wonderful day!",
        ],
        "ta": [
            "[Intro]\nவாருங்கள் குழந்தைகளே, பாடி ஆடலாம்!\nCome on little friends, let us sing and dance!",
            "[Verse 1]\nஒன்று இரண்டு மூன்று, இனிமையான பாட்டு!\nOne two three, counting under the tree!\nநான்கு ஐந்து ஆறு, டோட்டோ மிமியுடன்!\nFour five six, joyful happy beats!",
            "[Chorus]\nடோட்டோ மற்றும் மிமி பாடல், அனைவருக்கும் பிடிக்கும்!\nClapping hands together, jumping in the sun!\nமகிழ்ச்சியாகக் கற்றுக்கொள்வோம், உற்சாகமாய் ஆடுவோம்!\nLearning every number, having so much fun!",
            "[Verse 2]\nஏழு எட்டு ஒன்பது, மிகவும் எளிது!\nSeven eight nine, feeling super fine!\nபத்து வரை எண்ணி கைதட்டிப் பாடுவோம்!\nCounting up to ten, let us do it once again!",
            "[Chorus]\nடோட்டோ மற்றும் மிமி பாடல், அனைவருக்கும் பிடிக்கும்!\nClapping hands together, jumping in the sun!\nமகிழ்ச்சியாகக் கற்றுக்கொள்வோம், உற்சாகமாய் ஆடுவோம்!\nLearning every number, having so much fun!",
            "[Outro]\nநன்றாகக் கற்றுக்கொண்டோம், அருமை குழந்தைகளே!\nGood job everyone, hip hip hooray!\nமீண்டும் சந்திப்போம், போய் வருகிறோம்!\nSee you very soon, have a wonderful day!",
        ],
        "es": [
            "[Intro]\n¡Hola amiguitos! ¿Están listos para cantar y aprender con Toto y Mimi?\n¡Vamos a aplaudir y bailar juntos!",
            "[Verse 1]\nUno, dos, tres, ¡vamos a contar otra vez!\nMirando alrededor, ¡qué lindo es aprender!\nCuatro, cinco, seis, con Toto y Mimi cantaréis,\nSaltando con alegría, sonrisas encontraréis.",
            "[Chorus]\n¡Salta, salta, aplaude ya, bailando bajo el sol!\n¡Aprender cada día es una fiesta de amor!\nCon Toto y Mimi, amigos de verdad,\n¡Cantando juntos con felicidad!",
            "[Verse 2]\nSiete, ocho, nueve, ¡qué bien se siente!\nContando todos juntos, alegres y sonrientes,\n¡Ahora viene el diez, gritamos otra vez!\n¡Somos muy inteligentes, niños excelentes!",
            "[Chorus]\n¡Salta, salta, aplaude ya, bailando bajo el sol!\n¡Aprender cada día es una fiesta de amor!\nCon Toto y Mimi, amigos de verdad,\n¡Cantando juntos con felicidad!",
            "[Outro]\n¡Hurra! ¡Qué bien lo hicieron!\n¡Choca esos cinco y hasta la próxima! ¡Adiós, adiós!",
        ],
        "pt": [
            "[Intro]\nOlá amiguinhos! Vamos cantar e aprender com Toto e Mimi?\nVamos bater palminhas e dançar juntos!",
            "[Verse 1]\nUm, dois, três, vamos contar outra vez!\nOlhe ao redor, que lindo é aprender!\nQuatro, cinco, seis, com Toto e Mimi vocês vão ver,\nPulando de alegria e crescendo pra valer!",
            "[Chorus]\nPula, pula, bate palma, dançando ao sol!\nAprender todo dia é um lindo carrossel!\nCom Toto e Mimi, amigos do coração,\nCantando juntos uma linda canção!",
            "[Verse 2]\nSete, oito, nove, que sensação boa!\nContando todo mundo numa festa tão boa,\nAgora vem o dez, vamos falar outra vez!\nSomos muito espertos, campeões desta vez!",
            "[Chorus]\nPula, pula, bate palma, dançando ao sol!\nAprender todo dia é um lindo carrossel!\nCom Toto e Mimi, amigos do coração,\nCantando juntos uma linda canção!",
            "[Outro]\nViva! Parabéns amiguinhos!\nBate aqui na mão e até a próxima! Tchau, tchau!",
        ],
        "en": [
            "[Intro]\nWelcome little friends! Are you ready to learn with Toto and Mimi?\nLet us clap our hands and sing together!",
            "[Verse 1]\nOne, two, three, counting happy and free!\nLooking all around, tell me what you see!\nFour, five, six, learning easy tricks!\nWith Toto and Mimi, singing joyful beats!",
            "[Chorus]\nJump, jump, clap your hands, dancing in the sun!\nLearning every day is so much fun!\nWith Toto and Mimi, smiling bright and wide,\nBest little friends standing side by side!",
            "[Verse 2]\nSeven, eight, nine, feeling good and fine!\nCounting up together, shining in a line!\nNow comes ten, shout it out again!\nWe are clever learners, proud little friends!",
            "[Chorus]\nJump, jump, clap your hands, dancing in the sun!\nLearning every day is so much fun!\nWith Toto and Mimi, smiling bright and wide,\nBest little friends standing side by side!",
            "[Outro]\nHooray, wonderful job! You did it!\nGive a big high five, and we will see you next time! Bye-bye!",
        ],
    }

    if lang not in lyrics_by_lang:
        raise RuntimeError(
            f"No offline lyrics template for {lang}; configure a free-tier text key "
            "or provide a verified translation.")
    raw_lines = lyrics_by_lang[lang]
    full_lyrics = "\n\n".join(raw_lines)

    actions = [
        ("Happy Morning Greeting", "Toto and Mimi waving warmly with big friendly smiles in a vibrant preschool garden", "gentle slow zoom in", raw_lines[0]),
        ("Discovering and Pointing", "Toto holding an educational prop while Mimi claps excitedly beside him on a sunny meadow", "gentle pan right", raw_lines[1]),
        ("Learning Together Step 1", "Toto and Mimi pointing to colourful numbers and bouncing joyfully together", "slow zoom in", raw_lines[1]),
        ("Dancing Chorus Party", "Toto and Mimi dancing happily in the center of the frame, jumping and clapping hands in sync", "playful camera bounce and slow zoom in", raw_lines[2]),
        ("Cheerful Action Moment", "Toto spinning with a joyful smile while Mimi hops beside him in colourful pastel surroundings", "gentle pan left", raw_lines[3]),
        ("Learning Together Step 2", "Toto and Mimi counting colourful objects side by side in bright warm morning sunlight", "gentle slow zoom in", raw_lines[3]),
        ("Hero Chorus Dance", "Toto and Mimi in their most energetic dancing pose, arms raised joyfully, surrounded by sparkling cartoon stars", "energetic dance camera move", raw_lines[4]),
        ("Proud Celebration", "Toto giving Mimi a gentle high-five as both beam with accomplishment on a clean cartoon stage", "gentle pan right", raw_lines[4]),
        ("Wave Goodbye", "Toto and Mimi waving goodbye together with warm affectionate smiles, saying bye-bye to their friends", "slow zoom out to safe wide view", raw_lines[5]),
    ]

    scenes = []
    for sid in range(1, n_scenes + 1):
        idx = min(sid - 1, len(actions) - 1) if sid <= len(actions) else (sid - 1) % len(actions)
        title, prompt_desc, motion, lyric_text = actions[idx]
        role = "chorus_hero" if (sid == n_scenes // 2 or (sid == 4 and n_scenes >= 4)) else ("intro" if sid == 1 else ("outro" if sid == n_scenes else "verse"))
        prompt = (
            f"A vibrant original 3D children's cartoon frame featuring Toto (a cheerful orange ginger kitten with amber eyes wearing blue overalls) "
            f"and Mimi (a gentle white rabbit girl with lavender floral dress) together in the central 70% of the 16:9 widescreen canvas with comfortable border breathing room. "
            f"{prompt_desc}. Soft cinematic rim lighting, 8k resolution, joyful preschool cartoon aesthetic, completely clean uncluttered background."
        )
        scenes.append({
            "id": sid,
            "role": role,
            "title": f"{title} - Scene {sid}",
            "prompt": prompt,
            "motion": motion,
            "lyric": lyric_text.split("\n")[-1] if "\n" in lyric_text else lyric_text,
        })

    if not any(s["role"] == "chorus_hero" for s in scenes):
        scenes[len(scenes) // 2]["role"] = "chorus_hero"

    title_prefix = {
        "te": "తోటో మిమి సరదా పాట",
        "hi": "तोतो और मिमी का बालगीत",
        "ta": "டோட்டோ மற்றும் மிமி பாடல்",
        "es": "Canciones Infantiles Toto & Mimi",
        "pt": "Músicas Infantis Toto & Mimi",
        "en": "Toto & Mimi Kids Songs",
    }.get(lang, "Toto & Mimi Kids Songs")

    main_title = f"{clean_topic} | {title_prefix}"
    channel_name = cfg.get("name", "Preschool")
    yt_title = f"{clean_topic} with Toto & Mimi | {channel_name} Educational Nursery Rhymes"[:98]

    return {
        "title": main_title,
        "youtube_title": yt_title,
        "description": (
            f"Join Toto and Mimi in this fun and educational song: {clean_topic}!\n\n"
            f"Perfect for preschoolers, toddlers, and young learners to sing along, dance, and learn. "
            f"Featuring high-retention melodies, cheerful rhymes, and positive preschool reinforcement.\n\n"
            f"Lyrics:\n{full_lyrics}\n\n"
            f"#TotoAndMimi #KidsSongs #PreschoolLearning #NurseryRhymes #{channel_name.replace(' ', '')}"
        ),
        "tags": [
            "Toto and Mimi", "kids songs", "nursery rhymes", "preschool learning",
            "educational song for children", clean_topic.lower(), channel_name.lower(),
            "toddler songs", "kindergarten learning", "children music"
        ],
        "lyrics": full_lyrics,
        "suno_style": "Joyful upbeat preschool nursery rhyme, acoustic guitar, clapping rhythm, glockenspiel, children choir, 122 BPM",
        "scenes": scenes,
        "lang": lang,
        "generation": {"lyrics": "offline_template", "verified": False},
    }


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
    provider = resolved_provider("llm")
    if provider == "local":
        return _fallback_plan(topic, n_scenes, lang)
    if provider == "gemini":
        from pipeline import gemini
        print(f"   Calling Gemini ({GEMINI_TEXT_MODEL}) for {cfg['name']}...")
        try:
            raw = gemini.plan_json(_system(lang), prompt).strip()
        except Exception as e:
            if not config.FREE_ONLY and ANTHROPIC_API_KEY:
                print(f"   Gemini plan failed ({e}); falling back to Claude...")
                try:
                    raw = _claude(prompt, lang, cfg)
                except Exception as e_claude:
                    print(f"   Claude also failed ({e_claude}); generating high-retention preschool plan via offline template...")
                    return _fallback_plan(topic, n_scenes, lang)
            else:
                print(f"   Gemini plan unavailable ({e}); generating high-retention preschool plan via offline template (100% Free)...")
                return _fallback_plan(topic, n_scenes, lang)
    else:
        try:
            raw = _claude(prompt, lang, cfg)
        except Exception as e:
            print(f"   Claude plan failed ({e}); generating high-retention preschool plan via offline template...")
            return _fallback_plan(topic, n_scenes, lang)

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
