"""
Toto & Mimi Bot - Central config.
NEVER hardcode passwords/keys here. All secrets come from .env
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent
OUTPUT = ROOT / "output"
DATA = ROOT / "data"
OUTPUT.mkdir(exist_ok=True)

# ---------- SECRETS (from .env) ----------
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
LEONARDO_API_KEY  = os.getenv("LEONARDO_API_KEY")
KLING_ACCESS_KEY  = os.getenv("KLING_ACCESS_KEY")
KLING_SECRET_KEY  = os.getenv("KLING_SECRET_KEY")
SUNO_API_KEY      = os.getenv("SUNO_API_KEY")        # optional, third-party
TELEGRAM_TOKEN    = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID  = os.getenv("TELEGRAM_CHAT_ID")

# YouTube uses OAuth (client_secret.json + token.json), NOT a password
YT_CLIENT_SECRET  = ROOT / "client_secret.json"
YT_TOKEN          = ROOT / "token.json"        # legacy single-channel token

# Instagram Graph API (Business/Creator account linked to a Facebook Page)
IG_APP_ID         = os.getenv("IG_APP_ID")
IG_APP_SECRET     = os.getenv("IG_APP_SECRET")
IG_ACCESS_TOKEN   = os.getenv("IG_ACCESS_TOKEN")     # long-lived page token

# ---------- MODEL ----------
# One place to change the Claude model. Retired IDs return 404, so this is
# the first thing to check if step 1 suddenly stops working.
CLAUDE_MODEL = "claude-opus-5"

# ---------- LANGUAGES / CHANNELS ----------
# One YouTube channel per language: YouTube recommends by language, so a
# mixed-language channel competes with itself. Each channel therefore needs
# its OWN OAuth token file - one client_secret.json can mint all four, but
# you must consent once per channel.
#
# Every language also carries its own Instagram user id (all four may point
# at the same IG account if you only run one).
LANGUAGES = {
    "te": {
        "name":        "Telugu",
        "native":      "తెలుగు",
        "channel":     "Toto & Mimi Telugu",
        "token":       ROOT / "tokens" / "token_te.json",
        "ig_user_env": "IG_USER_ID_TE",
        # bilingual: Telugu lines carry the song, English lines teach the word
        "lyric_rule":  "Alternate Telugu and English lines. Telugu leads.",
        "suno_hint":   "clear Telugu pronunciation",
    },
    "en": {
        "name":        "English",
        "native":      "English",
        "channel":     "Toto & Mimi English",
        "token":       ROOT / "tokens" / "token_en.json",
        "ig_user_env": "IG_USER_ID_EN",
        "lyric_rule":  "English only. Simple words for 3-5 year olds.",
        "suno_hint":   "clear neutral English pronunciation",
    },
    "ta": {
        "name":        "Tamil",
        "native":      "தமிழ்",
        "channel":     "Toto & Mimi Tamil",
        "token":       ROOT / "tokens" / "token_ta.json",
        "ig_user_env": "IG_USER_ID_TA",
        "lyric_rule":  "Alternate Tamil and English lines. Tamil leads.",
        "suno_hint":   "clear Tamil pronunciation",
    },
    "hi": {
        "name":        "Hindi",
        "native":      "हिन्दी",
        "channel":     "Toto & Mimi Hindi",
        "token":       ROOT / "tokens" / "token_hi.json",
        "ig_user_env": "IG_USER_ID_HI",
        "lyric_rule":  "Alternate Hindi and English lines. Hindi leads.",
        "suno_hint":   "clear Hindi pronunciation",
    },
    "es": {
        "name":        "Spanish",
        "native":      "Español",
        "channel":     "Toto & Mimi Spanish",
        "token":       ROOT / "tokens" / "token_es.json",
        "ig_user_env": "IG_USER_ID_ES",
        "lyric_rule":  "Alternate Spanish and English lines. Spanish leads.",
        "suno_hint":   "clear Spanish pronunciation",
    },
    "pt": {
        "name":        "Portuguese",
        "native":      "Português",
        "channel":     "Toto & Mimi Portuguese",
        "token":       ROOT / "tokens" / "token_pt.json",
        "ig_user_env": "IG_USER_ID_PT",
        "lyric_rule":  "Alternate Portuguese and English lines. Portuguese leads.",
        "suno_hint":   "clear Portuguese pronunciation",
    },
}

DEFAULT_LANG = "te"


def lang(code: str) -> dict:
    """Look up a language config, failing loudly on a typo."""
    if code not in LANGUAGES:
        raise KeyError(f"Unknown language {code!r}. "
                       f"Valid: {', '.join(LANGUAGES)}")
    return LANGUAGES[code]


def ig_user_id(code: str):
    """Instagram business user id for one language, or None if not configured."""
    return os.getenv(lang(code)["ig_user_env"])


# Where the dashboard keeps its state
DB_PATH = ROOT / "totomimi.db"
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "sqlite") # "sqlite" or "supabase"

# ---------- BRAND CONSTANTS ----------
CHANNEL_NAME = "Toto & Mimi"
CONTACT_EMAIL = "totomimi.official@gmail.com"

CHARACTER_REF = DATA / "master_reference.png"   # Toto+Mimi side-by-side image

TOTO = ("the fluffy orange kitten boy with big amber eyes, white muzzle, "
        "blue kurta shirt")
MIMI = ("the girl in pink bunny hood with mint green frock and yellow bow")

STYLE_SUFFIX = ("3D Pixar-style kids animation, bright saturated colors, "
                "soft studio lighting")

IMAGE_NEGATIVE = (
    "extra limbs, extra fingers, deformed hands, duplicate objects, face "
    "distortion, blurry, human face on kitten, different character design, "
    "adult proportions, dull colors, dark lighting, realistic photo, text, "
    "watermark, creepy"
)

VIDEO_NEGATIVE = (
    "face morphing, character changing, distortion, extra limbs, extra "
    "fingers, blurry, objects appearing or disappearing, duplicate items, "
    "fast chaotic motion, background flickering, color shifting"
)

SUNO_STYLE = (
    "upbeat Indian children's pop song, strong punchy bass line, deep kick "
    "drum, groovy bassline, energetic dhol and tabla rhythm, bright marimba "
    "and xylophone, claps, 106 BPM, powerful confident child voices singing "
    "with full energy and strong projection, catchy belted chorus, lively "
    "call and response with short dramatic pauses, professional polished "
    "mix, clear Telugu pronunciation, radio-quality"
)

# ---------- PRODUCTION RULES (learned from Video 1 & 2) ----------
CLIP_SECONDS = 5           # Kling clip length
MIN_SPEED = 0.55           # slowest we stretch a clip
MAX_SPEED = 1.25           # fastest we compress
HERO_REPEAT_MAX = 3        # chorus clip reused at most 3x

UPLOAD_DEFAULTS = {
    "categoryId": "27",          # Education
    "madeForKids": True,
    "language": "te",            # Telugu
    "privacyStatus": "private",  # becomes scheduled on publishAt
}
