"""
TEST 1 - SETUP / PRE-FLIGHT
───────────────────────────
Before touching any API: are the secrets, files and libraries in place?
Everything else in this suite depends on this passing.

Run alone:  python tests/test_1_setup.py
"""
from _harness import ROOT, ok, bad, warn, skip, mask, is_placeholder

import importlib
import os
from pathlib import Path

# Keys each provider needs; only the providers actually selected are required
# (see config.resolved_provider - one Gemini key can cover plan + images).
PROVIDER_KEYS = {
    "gemini":   {"GEMINI_API_KEY": "Gemini - lyrics plan / scene images"},
    "claude":   {"ANTHROPIC_API_KEY": "Claude - lyrics + scene plan (step 1)"},
    "leonardo": {"LEONARDO_API_KEY": "Leonardo - scene images (step 4)"},
    "kling":    {"KLING_ACCESS_KEY": "Kling - image-to-video (step 5)",
                 "KLING_SECRET_KEY": "Kling - image-to-video (step 5)"},
    "lyria":    {"GEMINI_API_KEY": "Lyria - automatic song"},
}
BASE_KEYS = {
    "TELEGRAM_BOT_TOKEN": "Telegram - alerts, reset codes, previews",
    "TELEGRAM_CHAT_ID":   "Telegram - alerts, reset codes, previews",
}


def required_keys() -> dict:
    import importlib
    import config
    importlib.reload(config)      # pick up keys loaded from the env file
    keys = dict(BASE_KEYS)
    for step in ("llm", "image", "video", "song"):
        keys.update(PROVIDER_KEYS.get(config.resolved_provider(step), {}))
    return keys


REQUIRED_KEYS = BASE_KEYS

OPTIONAL_KEYS = {
    "SUNO_API_KEY": "optional third-party Suno wrapper (song step is manual)",
}

PACKAGES = [
    ("anthropic",                 "anthropic"),
    ("requests",                  "requests"),
    ("dotenv",                    "python-dotenv"),
    ("librosa",                   "librosa"),
    ("numpy",                     "numpy"),
    ("PIL",                       "Pillow"),
    ("moviepy",                   "moviepy"),
    ("googleapiclient",           "google-api-python-client"),
    ("google_auth_oauthlib",      "google-auth-oauthlib"),
]


def _env_path():
    """Server: /srv/toto/toto.env (systemd loads it). Local PC: toto/.env."""
    if os.getenv("TOTO_ENV_FILE"):
        return Path(os.environ["TOTO_ENV_FILE"])
    server = Path("/srv/toto/toto.env")
    return server if server.exists() else ROOT / ".env"


def check_env_file():
    env = _env_path()
    if not env.exists():
        return bad(
            "1.1  .env file",
            f"{env} does not exist - every API key is missing",
            "Server: sudo bash toto/deploy/full_deploy.sh creates /srv/toto/toto.env. "
            "PC: copy .env.example .env and paste your keys",
        )
    return ok("1.1  .env file", f"found at {env}")


def check_required_keys():
    from dotenv import load_dotenv
    load_dotenv(_env_path())
    REQUIRED_KEYS = required_keys()
    missing, placeholder, good = [], [], []
    for key, purpose in REQUIRED_KEYS.items():
        v = os.getenv(key)
        if not v:
            missing.append(key)
        elif is_placeholder(v):
            placeholder.append(key)
        else:
            good.append(f"{key} ({mask(v)})")

    if missing or placeholder:
        parts = []
        if missing:
            parts.append("MISSING: " + ", ".join(missing))
        if placeholder:
            parts.append("STILL PLACEHOLDER: " + ", ".join(placeholder))
        return bad(
            "1.2  required API keys",
            " | ".join(parts) + f"  ({len(good)}/{len(REQUIRED_KEYS)} usable)",
            "Fill these in toto.env. Cheapest: one GEMINI_API_KEY covers the plan and "
            "the images (aistudio.google.com); clips are free (Ken Burns).",
        )
    return ok("1.2  required API keys", f"all {len(REQUIRED_KEYS)} present")


def check_optional_keys():
    results = []
    for key, purpose in OPTIONAL_KEYS.items():
        v = os.getenv(key)
        if not v or is_placeholder(v):
            results.append(skip(f"1.3  {key}", f"not set - {purpose}"))
        else:
            results.append(ok(f"1.3  {key}", mask(v)))
    return results


def check_data_files():
    out = []
    data = ROOT / "data"
    if not data.exists():
        return [bad(
            "1.4  data/ folder",
            "data/ does not exist",
            "Create data/ and put master_reference.png (Toto+Mimi) inside it.",
        )]
    out.append(ok("1.4  data/ folder", str(data)))

    ref = ROOT / "data" / "master_reference.png"
    if ref.exists():
        out.append(ok("1.5  master_reference.png", f"{ref.stat().st_size // 1024} KB"))
    else:
        out.append(warn(
            "1.5  master_reference.png",
            "missing - config.CHARACTER_REF points at a file that is not there",
            "Add data/master_reference.png. NOTE: images.py imports CHARACTER_REF "
            "but never sends it to Leonardo, so character consistency is not wired "
            "up yet either way - see the report.",
        ))
    return out


def check_youtube_oauth():
    """
    Four languages = four channels = four separate OAuth tokens. One
    client_secret.json mints them all, but you consent once per channel.
    """
    from config import LANGUAGES
    from pipeline.upload import token_path_for

    cs = ROOT / "client_secret.json"
    # On the server the token files (made on a PC, uploaded in the dashboard)
    # carry their own client id/secret, so client_secret.json is optional there.
    if not cs.exists() and any(token_path_for(lg).exists() for lg in LANGUAGES):
        done = [cfg["name"] for lg, cfg in LANGUAGES.items() if token_path_for(lg).exists()]
        return ok("1.6  YouTube OAuth", f"authorised by uploaded token: {', '.join(done)}")
    if not cs.exists():
        return bad(
            "1.6  YouTube client_secret.json",
            "missing - upload step (9) cannot authenticate any channel",
            "Google Cloud Console -> enable YouTube Data API v3 -> create an "
            "OAuth Desktop client -> download JSON as client_secret.json in the project root.",
        )

    done = [cfg["name"] for lg, cfg in LANGUAGES.items() if token_path_for(lg).exists()]
    todo = [cfg["name"] for lg, cfg in LANGUAGES.items() if not token_path_for(lg).exists()]

    if not done:
        return warn(
            "1.6  YouTube OAuth",
            f"client_secret.json present; 0 of {len(LANGUAGES)} channels authorised",
            "Authorise each channel once: python tests/run_all.py --only youtube --auth",
        )
    if todo:
        return warn(
            "1.6  YouTube OAuth",
            f"authorised: {', '.join(done)} | not yet: {', '.join(todo)}",
            "Each language uploads to its own channel, so each needs its own consent.",
        )
    return ok("1.6  YouTube OAuth",
              f"all {len(done)} channels authorised ({', '.join(done)})")


def check_packages():
    missing = []
    for import_name, pip_name in PACKAGES:
        try:
            importlib.import_module(import_name)
        except Exception:
            missing.append(pip_name)
    if missing:
        return bad(
            "1.7  python packages",
            "not importable: " + ", ".join(missing),
            "Run:  pip install -r requirements.txt",
        )
    return ok("1.7  python packages", f"all {len(PACKAGES)} import cleanly")


def check_ffmpeg():
    """moviepy needs an ffmpeg binary. Either system ffmpeg or the bundled one."""
    import shutil
    sys_ff = shutil.which("ffmpeg")
    try:
        import imageio_ffmpeg
        bundled = imageio_ffmpeg.get_ffmpeg_exe()
        bundled_ok = os.path.exists(bundled)
    except Exception:
        bundled, bundled_ok = None, False

    if sys_ff:
        return ok("1.8  ffmpeg", f"system ffmpeg at {sys_ff}")
    if bundled_ok:
        return ok("1.8  ffmpeg", f"using bundled imageio-ffmpeg ({os.path.basename(bundled)})")
    return bad(
        "1.8  ffmpeg",
        "no ffmpeg found (system or bundled) - video assembly (step 6) will fail",
        "Run:  choco install ffmpeg    OR    pip install imageio[ffmpeg]",
    )


def check_moviepy_version():
    """assemble.py uses the moviepy v2 API. v1.x would crash at import."""
    import moviepy
    v = getattr(moviepy, "__version__", "unknown")
    major = str(v).split(".")[0]
    try:
        from moviepy import VideoFileClip, vfx  # noqa: F401
        _ = vfx.MultiplySpeed
    except Exception as e:
        return bad(
            "1.9  moviepy v2 API",
            f"moviepy {v} installed but v2 API missing: {e}",
            "assemble.py needs moviepy 2.x. Run:  pip install 'moviepy>=2.0'",
        )
    if major == "1":
        return bad(
            "1.9  moviepy v2 API",
            f"moviepy {v} is v1 - assemble.py uses v2 syntax",
            "pip install 'moviepy>=2.0'",
        )
    return ok("1.9  moviepy v2 API", f"moviepy {v}, MultiplySpeed/with_effects available")


def check_gitignore():
    """
    The README promises .env is git-ignored. Verify that is actually true -
    a committed key is a rotate-everything incident.
    """
    gi = ROOT / ".gitignore"
    if not gi.exists():
        return bad(
            "1.10 .gitignore",
            "missing - .env and OAuth tokens are NOT protected from commits",
            "Create .gitignore covering .env, tokens/, client_secret.json",
        )
    # Ask git itself, rather than substring-matching the file. A pattern with
    # a TRAILING comment ("tokens/   # oauth") is not a comment at all - git
    # reads it as a literal pattern that matches nothing, so a text search
    # passes while the secrets stay tracked.
    import subprocess
    must = [".env", "client_secret.json", "token.json",
            "tokens/token_te.json", "totomimi.db", "output/x.mp4"]
    try:
        proc = subprocess.run(
            ["git", "check-ignore", "--no-index", "-v", *must],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        return warn("1.10 .gitignore",
                    "git not on PATH - could not verify the rules actually apply",
                    "Install git, or check manually with: git check-ignore -v .env")

    covered = {line.rsplit("\t", 1)[-1].strip()
               for line in proc.stdout.splitlines() if line.strip()}
    missing = [m for m in must if m not in covered]
    if missing:
        return bad("1.10 .gitignore",
                   "git would COMMIT these: " + ", ".join(missing),
                   "Remember git only honours '#' at the start of a line - a "
                   "trailing comment makes the whole pattern literal.")

    # data/ must NOT be ignored: the character sheet has to ship with the repo
    ref = subprocess.run(["git", "check-ignore", "-q", "data/master_reference.png"],
                         cwd=ROOT, capture_output=True, timeout=30)
    if ref.returncode == 0:
        return bad("1.10 .gitignore",
                   "data/master_reference.png is ignored, but it is required input",
                   "Un-ignore data/ - a clone without the character sheet drifts.")

    return ok("1.10 .gitignore",
              f"git confirms {len(must)} secret/output paths excluded; "
              "character sheet correctly included")


def run():
    results = [check_env_file(), check_required_keys()]
    results += check_optional_keys()
    results += check_data_files()
    results += [check_youtube_oauth(), check_packages(),
                check_ffmpeg(), check_moviepy_version(), check_gitignore()]
    return results


if __name__ == "__main__":
    from run_all import report
    report("TEST 1 - SETUP", run())
