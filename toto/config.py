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
YT_TOKEN          = ROOT / "token.json"        # shared single-channel token

# Google Gemini API (aistudio.google.com -> Get API key). One key covers the
# lyrics plan, the scene images and (optionally) the song. Note: a Google AI
# Pro *app* subscription does not pay for API calls - the API key has its own
# free tier and its own billing.
GEMINI_API_KEY    = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
# Optional second key from a project WITHOUT billing (AI Studio free tier). Used
# first for text-only work (plan, lyric timing, shot plan, quality checks), so
# that work costs nothing; the paid key is used when the free one is busy.
GEMINI_FREE_API_KEY = os.getenv("GEMINI_FREE_API_KEY") or None

# Strict free mode is the safe default: provider overrides cannot enable a
# paid model. Set FREE_ONLY=0 only when paid services are intentionally allowed.
FREE_ONLY = os.getenv("FREE_ONLY", "1").strip().lower() not in ("0", "false", "no")

# ---------- PROVIDERS (cheapest durable default first) ----------
# Each step picks a provider. "auto" = the cheapest one whose key is present.
#   LLM_PROVIDER    gemini | claude          lyrics + scene plan
#   IMAGE_PROVIDER  gemini | leonardo        scene images
#   VIDEO_PROVIDER  veo | kenburns | kling   veo = animated shot per lyric line (Gemini key)
#                                            kenburns = free camera moves on stills
#   SONG_PROVIDER   manual | lyria           manual = upload your Suno song
def _provider(env: str, default: str, choices: tuple) -> str:
    v = (os.getenv(env) or default).strip().lower()
    return v if v in choices else default

LLM_PROVIDER   = _provider("LLM_PROVIDER", "auto", ("auto", "gemini", "claude"))
IMAGE_PROVIDER = _provider("IMAGE_PROVIDER", "auto", ("auto", "gemini", "leonardo"))
VIDEO_PROVIDER = _provider("VIDEO_PROVIDER", "kenburns", ("kenburns", "kling", "veo"))
SONG_PROVIDER  = _provider("SONG_PROVIDER", "manual", ("manual", "lyria"))

# Model ids live here (and can be overridden in toto.env) because Google
# retires model ids on a schedule; "gemini-flash-latest" is Google's moving
# alias, so the text step survives retirements without a code change.
GEMINI_TEXT_MODEL  = os.getenv("GEMINI_TEXT_MODEL", "gemini-flash-latest")
GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
LYRIA_MODEL        = os.getenv("LYRIA_MODEL", "lyria-3.5")

# Veo (VIDEO_PROVIDER=veo): one animated shot per lyric line. Prices are per
# second of generated video and only used for the cost estimate and the cap.
VEO_MODEL          = os.getenv("VEO_MODEL", "veo-3.1-lite-generate-preview")
VEO_RESOLUTION     = os.getenv("VEO_RESOLUTION", "720p")
VEO_PRICE_PER_SEC  = float(os.getenv("VEO_PRICE_PER_SEC", "0.05"))
VEO_MAX_SECONDS    = int(os.getenv("VEO_MAX_SECONDS", "120"))   # cost cap per video
# Google allows this many Veo requests a day on the account (measured 5 Oct 2026:
# 10, then 429 until midnight Pacific). New videos are planned with at most
# VEO_MAX_SHOTS animated shots so one video fits in one day's limit.
VEO_DAILY_LIMIT    = int(os.getenv("VEO_DAILY_LIMIT", "10"))
VEO_MAX_SHOTS      = int(os.getenv("VEO_MAX_SHOTS", str(max(1, VEO_DAILY_LIMIT - 1))))
IMAGE_PRICE        = float(os.getenv("IMAGE_PRICE", "0.067"))
SONG_PRICE         = float(os.getenv("SONG_PRICE", "0.08"))
TEXT_PRICE_IN_PER_M  = float(os.getenv("TEXT_PRICE_IN_PER_M", "0.75"))    # paid key only
TEXT_PRICE_OUT_PER_M = float(os.getenv("TEXT_PRICE_OUT_PER_M", "3.75"))

# Spend guard: the autopilot stops starting renders when this month's estimated
# Gemini spend would pass the budget (change it in Telegram: /budget 60).
# Telegram alerts at 50 %, 80 % and 100 %.
MONTHLY_BUDGET_USD = float(os.getenv("MONTHLY_BUDGET_USD", "80"))
USD_TO_INR         = float(os.getenv("USD_TO_INR", "96"))

# Song quality (Lyria): every song is listened to before any visuals are paid for.
SONG_TRIES         = int(os.getenv("SONG_TRIES", "3"))       # Lyria attempts per video
SONG_MIN_CLARITY   = float(os.getenv("SONG_MIN_CLARITY", "7"))   # 0-10, accept at once
SONG_MIN_VOICE     = float(os.getenv("SONG_MIN_VOICE", "6"))     # 0-10 vs the channel voice
SONG_HARD_MIN      = float(os.getenv("SONG_HARD_MIN", "5"))      # below: stop, pay nothing more
FRAME_MIN_SCORE    = float(os.getenv("FRAME_MIN_SCORE", "7"))    # first frame vs character sheet


def resolved_provider(step: str) -> str:
    """The provider a step will actually use, given the keys present."""
    if FREE_ONLY:
        if step == "llm":
            return "gemini" if GEMINI_FREE_API_KEY else "local"
        if step == "image":
            return "free"
        if step == "video":
            return "kenburns"
        if step == "song":
            return "manual"
    if step == "llm":
        if LLM_PROVIDER != "auto":
            return LLM_PROVIDER
        return "gemini" if GEMINI_API_KEY else "claude"
    if step == "image":
        if IMAGE_PROVIDER != "auto":
            return IMAGE_PROVIDER
        return "gemini" if GEMINI_API_KEY else "leonardo"
    if step == "video":
        return VIDEO_PROVIDER
    if step == "song":
        return SONG_PROVIDER
    raise KeyError(step)

# Instagram Graph API (Business/Creator account linked to a Facebook Page)
IG_APP_ID         = os.getenv("IG_APP_ID")
IG_APP_SECRET     = os.getenv("IG_APP_SECRET")
# One long-lived Facebook Page token posts the Shorts as Reels on the Page AND on
# the Instagram account linked to it (deploy/lightsail/setup_meta.sh fills these).
META_GRAPH_VERSION = os.getenv("META_GRAPH_VERSION", os.getenv("IG_GRAPH_VERSION", "v25.0"))
META_PAGE_ID      = os.getenv("META_PAGE_ID", "")
META_PAGE_TOKEN   = os.getenv("META_PAGE_TOKEN", "")
IG_ACCESS_TOKEN   = os.getenv("IG_ACCESS_TOKEN") or META_PAGE_TOKEN or None   # long-lived page token
# Free-first defaults: social publishing remains off until the platform keys are
# configured, but the app is ready to publish automatically once each account is
# connected. This keeps local/cheap runs live without a paid upgrade.
SOCIAL_AUTOPUBLISH = os.getenv("SOCIAL_AUTOPUBLISH", "1") == "1"
YOUTUBE_CHANNEL_URL = os.getenv("YOUTUBE_CHANNEL_URL", "")     # "Full song" link in Reel captions

# ---------- MODEL ----------
# One place to change the Claude model. Retired IDs return 404, so this is
# the first thing to check if step 1 suddenly stops working.
CLAUDE_MODEL = "claude-opus-5"

# ---------- LANGUAGES / CHANNELS ----------
# Localized videos are published to the one Toto & Mimi YouTube channel using
# one OAuth token. Language-specific output and legacy token paths are retained
# so older installs can migrate an unambiguous existing token safely.
#
# Every language also carries its own Instagram user id; all can point at one
# shared account when that is the channel setup.
LANGUAGES = {
    "te": {
        "name":        "Telugu",
        "native":      "తెలుగు",
        "iso_639_2":   "tel",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_te.json",
        "ig_user_env": "IG_USER_ID_TE",
        # bilingual: Telugu lines carry the song, English lines teach the word
        "lyric_rule":  "Alternate Telugu and English lines. Telugu leads.",
        "suno_hint":   "clear Telugu pronunciation",
    },
    "en": {
        "name":        "English",
        "native":      "English",
        "iso_639_2":   "eng",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_en.json",
        "ig_user_env": "IG_USER_ID_EN",
        "lyric_rule":  "English only. Simple words for 3-5 year olds. Catchy preschool call and response.",
        "suno_hint":   "clear neutral English pronunciation",
    },
    "ta": {
        "name":        "Tamil",
        "native":      "தமிழ்",
        "iso_639_2":   "tam",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_ta.json",
        "ig_user_env": "IG_USER_ID_TA",
        "lyric_rule":  "Alternate Tamil and English lines. Tamil leads.",
        "suno_hint":   "clear Tamil pronunciation",
    },
    "hi": {
        "name":        "Hindi",
        "native":      "हिन्दी",
        "iso_639_2":   "hin",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_hi.json",
        "ig_user_env": "IG_USER_ID_HI",
        "lyric_rule":  "Alternate Hindi and English lines. Hindi leads. Use a lively, repetitive preschool rhythm.",
        "suno_hint":   "clear Hindi pronunciation",
    },
}

GLOBAL_LANGUAGES = {
    "es": {
        "name":        "Spanish",
        "native":      "Español",
        "iso_639_2":   "spa",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_es.json",
        "ig_user_env": "IG_USER_ID_ES",
        "lyric_rule":  "Spanish preschool nursery rhyme. High energy, repetitive 4-line verses with a joyful chorus. Simple vocabulary for 2-5 year olds.",
        "suno_hint":   "clear neutral Latin American Spanish pronunciation, cheerful melodic child vocals",
    },
    "pt": {
        "name":        "Portuguese",
        "native":      "Português",
        "iso_639_2":   "por",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_pt.json",
        "ig_user_env": "IG_USER_ID_PT",
        "lyric_rule":  "Brazilian Portuguese preschool nursery rhyme. Bouncy syncopated rhythms, repetitive catchy refrains. Simple everyday words for toddlers.",
        "suno_hint":   "clear Brazilian Portuguese pronunciation, vibrant playful child voices",
    },
    "ar": {
        "name":        "Arabic",
        "native":      "العربية",
        "iso_639_2":   "ara",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_ar.json",
        "ig_user_env": "IG_USER_ID_AR",
        "lyric_rule":  "Modern Standard Arabic educational children's song. Rhythmic, melodic, cheerful, repetitive call-and-response. Simple words teaching core concepts.",
        "suno_hint":   "clear Modern Standard Arabic pronunciation, joyful belted child vocals",
    },
    "id": {
        "name":        "Indonesian",
        "native":      "Bahasa Indonesia",
        "iso_639_2":   "ind",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_id.json",
        "ig_user_env": "IG_USER_ID_ID",
        "lyric_rule":  "Indonesian preschool nursery style (Lagu Anak). Bouncy, joyful, repetitive 3-4 word phrases, easy for toddlers to sing along.",
        "suno_hint":   "clear Indonesian Bahasa pronunciation, bright cheerful child vocals",
    },
    "fr": {
        "name":        "French",
        "native":      "Français",
        "iso_639_2":   "fra",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_fr.json",
        "ig_user_env": "IG_USER_ID_FR",
        "lyric_rule":  "French nursery rhyme (Comptines) style. Playful cadence, rhyming couplets, repetitive chorus. Simple words for 2-5 year olds.",
        "suno_hint":   "clear French pronunciation, sweet playful child vocals",
    },
    "de": {
        "name":        "German",
        "native":      "Deutsch",
        "iso_639_2":   "deu",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_de.json",
        "ig_user_env": "IG_USER_ID_DE",
        "lyric_rule":  "Traditional German preschool sing-along. Rhythmic, bouncy, clear rhymes, simple vocabulary for toddlers.",
        "suno_hint":   "clear German pronunciation, warm energetic child voices",
    },
    "bn": {
        "name":        "Bengali",
        "native":      "বাংলা",
        "iso_639_2":   "ben",
        "channel":     "Toto & Mimi",
        "legacy_token": ROOT / "tokens" / "token_bn.json",
        "ig_user_env": "IG_USER_ID_BN",
        "lyric_rule":  "Bengali children rhyme style (Chotoder Gaan). Rhythmic, melodious, repetitive playful hooks.",
        "suno_hint":   "clear Bengali pronunciation, sweet joyful child vocals",
    },
}

ALL_LANGUAGES = {**LANGUAGES, **GLOBAL_LANGUAGES}
# Merge all global languages into LANGUAGES dict for backward compatibility
DEFAULT_LANG = "te"


def lang(code: str) -> dict:
    """Look up a language config, failing loudly on a typo."""
    if code in ALL_LANGUAGES:
        return ALL_LANGUAGES[code]
    raise KeyError(f"Unknown language {code!r}. Valid: {', '.join(ALL_LANGUAGES)}")


def ig_user_id(code: str):
    """Instagram business user id for one language, or None if not configured."""
    return os.getenv(lang(code)["ig_user_env"]) or os.getenv("IG_USER_ID_TE") or os.getenv("META_PAGE_ID")


# Where the dashboard keeps its state
DB_PATH = Path(os.getenv("TOTO_DB") or ROOT / "totomimi.db")
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "sqlite") # "sqlite" or "supabase"

# ---------- BRAND CONSTANTS ----------
CHANNEL_NAME = "Toto & Mimi"
CONTACT_EMAIL = "totomimi.official@gmail.com"

# YouTube locks every video uploaded through an API project that has not passed
# Google's YouTube API audit as Private, with no appeal (support.google.com/youtube/
# answer/7300965). Until the audit passes, an approved video is NOT uploaded by the
# server: the bot sends the files and texts to Telegram to upload in YouTube Studio.
# Set YOUTUBE_API_AUDITED=1 in toto.env once Google approves the audit.
YOUTUBE_API_AUDITED = os.getenv("YOUTUBE_API_AUDITED", "0") == "1"
PUBLIC_URL          = os.getenv("PUBLIC_URL", "https://totomimi.com").rstrip("/")
# Shorts go out at these times (IST), never two at once, starting the day after
# their video; 3 Shorts per video.
SHORT_TIMES         = os.getenv("SHORT_TIMES", "07:30, 17:30")
SHORTS_PER_VIDEO    = int(os.getenv("SHORTS_PER_VIDEO", "3"))

CHARACTER_REF = DATA / "master_reference.png"   # Toto+Mimi side-by-side image

TOTO = ("the fluffy orange kitten boy with big amber eyes, white muzzle, "
        "blue kurta shirt")
MIMI = ("the girl in pink bunny hood with mint green frock and yellow bow")
AMMAMMA = ("Ammamma, the kind Indian grandmother with SILVER-WHITE hair in a neat bun "
           "(never dark hair), gentle smile, soft cotton saree")

STYLE_SUFFIX = ("Original 3D children's cartoon animation, vibrant saturated primary colors, "
                "soft studio cinematic lighting, clean uncluttered background")

IMAGE_NEGATIVE = (
    "unwanted animals, random creatures, background animals, extra characters, third character, "
    "fantasy creatures, monsters, pets, strange creatures, cropped head, cropped body, out of frame, "
    "cut off limbs, characters cut off at edges, characters near frame border, duplicate characters, "
    "cloned Toto, cloned Mimi, multiple cats, multiple rabbits, twin characters, duplicate objects, "
    "extra copies of props, repeated objects, floating objects, extra limbs, extra arms, extra legs, "
    "extra fingers, deformed hands, deformed paws, face distortion, human face on kitten, "
    "different character design, adult proportions, dull colors, dark gloomy lighting, realistic photo, "
    "text, watermark, logo, creepy, distorted"
)

VIDEO_NEGATIVE = (
    "face morphing, character changing design, distortion, extra limbs, extra "
    "fingers, blurry, objects appearing or disappearing, duplicate items, "
    "duplicated characters, cloned characters, extra copies of props, repeated "
    "objects, characters sliding off screen, edge clipping, "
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

# Declare AI-generated content on upload (YouTube "Altered or synthetic content").
AI_DISCLOSURE = os.getenv("AI_DISCLOSURE", "1") != "0"

UPLOAD_DEFAULTS = {
    "categoryId": "27",          # Education
    "madeForKids": True,
    "language": "te",            # Telugu
    "privacyStatus": "private",  # becomes scheduled on publishAt
}
