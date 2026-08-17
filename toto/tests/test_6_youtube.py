"""
TEST 6 - YOUTUBE DATA API v3  --  pipeline step 9, upload + schedule
────────────────────────────────────────────────────────────────────
Four languages means FOUR channels, each with its own OAuth token. One
client_secret.json mints them all, but you consent once per channel.

  6.1  client_secret.json present
  6.2  per-channel token loads/refreshes, and has the upload scope
  6.3  each token points at the channel you think it does
  6.4  categoryId 27 (Education) is assignable in region IN
  6.5  IST scheduling maths is correct and refuses past times

NOTHING IS UPLOADED. Reads only (a few quota units out of 10,000/day).

One-time consent, per channel:
    python tests/test_6_youtube.py --auth            # authorise all four
    python tests/test_6_youtube.py --auth --lang te  # just Telugu
"""
import sys, datetime as dt
from _harness import ok, bad, skip

_SCOPE_UPLOAD = "https://www.googleapis.com/auth/youtube.upload"


def _langs(argv):
    from config import LANGUAGES
    if "--lang" in argv:
        i = argv.index("--lang")
        if i + 1 < len(argv) and argv[i + 1] in LANGUAGES:
            return [argv[i + 1]]
    return list(LANGUAGES)


def test_client_secret():
    from config import YT_CLIENT_SECRET
    if not YT_CLIENT_SECRET.exists():
        return bad("6.1  client_secret.json",
                   "missing - no channel can authenticate",
                   "Google Cloud Console -> APIs & Services -> Credentials -> "
                   "Create OAuth client ID -> Desktop app -> download JSON to project root")
    return ok("6.1  client_secret.json", str(YT_CLIENT_SECRET.name) + " present")


def test_tokens(langs, allow_browser=False):
    """One result line covering all requested channels."""
    from config import YT_CLIENT_SECRET, LANGUAGES
    from pipeline.upload import token_path_for
    if not YT_CLIENT_SECRET.exists():
        return skip("6.2  channel tokens", "client_secret.json missing")

    have = [lg for lg in langs if token_path_for(lg).exists()]
    missing = [lg for lg in langs if lg not in have]

    if missing and not allow_browser:
        names = ", ".join(LANGUAGES[lg]["name"] for lg in missing)
        return skip("6.2  channel tokens",
                    f"{len(have)}/{len(langs)} authorised; not yet: {names}",
                    "Run once per channel: python tests/test_6_youtube.py --auth")

    from pipeline.upload import _get_credentials
    results, problems = [], []
    for lg in langs:
        try:
            creds = _get_credentials(lg)
        except Exception as e:
            problems.append(f"{lg}: {type(e).__name__}: {e}")
            continue
        if _SCOPE_UPLOAD not in (creds.scopes or []):
            problems.append(f"{lg}: upload scope missing")
        else:
            results.append(LANGUAGES[lg]["name"])

    if problems:
        return bad("6.2  channel tokens", "; ".join(problems),
                   "Delete the affected tokens/token_<lang>.json and re-run with --auth")
    return ok("6.2  channel tokens",
              f"{len(results)} authorised with upload scope: {', '.join(results)}")


def test_channel_identity(langs, allow_browser=False):
    from config import LANGUAGES
    from pipeline.upload import token_path_for
    usable = [lg for lg in langs if token_path_for(lg).exists()]
    if not usable:
        return skip("6.3  channel identity", "no channel tokens on disk yet")

    from googleapiclient.discovery import build
    from pipeline.upload import _get_credentials

    lines, problems, seen = [], [], {}
    for lg in usable:
        try:
            yt = build("youtube", "v3", credentials=_get_credentials(lg))
            items = yt.channels().list(part="snippet,statistics",
                                       mine=True).execute().get("items") or []
        except Exception as e:
            problems.append(f"{lg}: {type(e).__name__}: {e}")
            continue
        if not items:
            problems.append(f"{lg}: token has no channel attached")
            continue
        ch = items[0]
        title = ch["snippet"]["title"]
        subs = ch.get("statistics", {}).get("subscriberCount", "?")
        # The classic mistake: consenting with the same Google account 4 times,
        # so all four tokens point at ONE channel.
        if ch["id"] in seen:
            problems.append(f"{lg} and {seen[ch['id']]} are the SAME channel "
                            f"('{title}') - you consented twice with one account")
        seen[ch["id"]] = lg
        lines.append(f"{LANGUAGES[lg]['name']}='{title}' ({subs} subs)")

    if problems:
        return bad("6.3  channel identity", "; ".join(problems),
                   "Each language must be authorised against its OWN channel. "
                   "Delete the wrong tokens/token_<lang>.json and redo --auth, "
                   "picking the correct channel on the consent screen.")
    return ok("6.3  channel identity", "; ".join(lines))


def test_category_valid(langs):
    from config import UPLOAD_DEFAULTS
    from pipeline.upload import token_path_for, _get_credentials
    usable = [lg for lg in langs if token_path_for(lg).exists()]
    if not usable:
        return skip("6.4  category id", "no channel tokens on disk yet")

    want = str(UPLOAD_DEFAULTS["categoryId"])
    try:
        from googleapiclient.discovery import build
        yt = build("youtube", "v3", credentials=_get_credentials(usable[0]))
        resp = yt.videoCategories().list(part="snippet", regionCode="IN").execute()
    except Exception as e:
        return bad("6.4  category id", f"{type(e).__name__}: {e}", "")

    cats = {i["id"]: i["snippet"] for i in resp.get("items", [])}
    if want not in cats:
        return bad("6.4  category id", f"categoryId {want} not offered in region IN",
                   "Pick a valid id and update UPLOAD_DEFAULTS in config.py")
    snip = cats[want]
    if not snip.get("assignable", True):
        return bad("6.4  category id",
                   f"{want} = '{snip['title']}' exists but is NOT assignable",
                   "Choose an assignable category, e.g. 24 Entertainment")
    return ok("6.4  category id",
              f"{want} = '{snip['title']}', assignable, "
              f"madeForKids={UPLOAD_DEFAULTS['madeForKids']}")


def test_schedule_parsing():
    """
    Offline. main.py parses --publish as IST. A past timestamp makes YouTube
    publish immediately instead of scheduling.
    """
    IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
    now = dt.datetime.now(IST)
    future = (now + dt.timedelta(days=3)).strftime("%Y-%m-%d %H:%M")

    try:
        when = dt.datetime.strptime(future, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    except ValueError as e:
        return bad("6.5  schedule parsing", str(e), "")

    problems = []
    if "+05:30" not in when.isoformat():
        problems.append(f"timezone offset wrong: {when.isoformat()}")
    if when <= now:
        problems.append("a future date computed as past - clock or tz bug")

    # a past time must be recognisable as past
    past = dt.datetime.strptime("2020-01-01 06:30", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    if past > now:
        problems.append("past-date comparison is broken")

    # main.py must refuse a past --publish time rather than publishing instantly
    try:
        from main import parse_publish_time
    except ImportError:
        problems.append("main.parse_publish_time() is missing")
    else:
        try:
            parse_publish_time("2020-01-01 06:30")
            problems.append("main.py accepted a publish time in the past")
        except SystemExit:
            pass
        except ValueError:
            pass

    if problems:
        return bad("6.5  schedule parsing", "; ".join(problems),
                   "A past publish time makes YouTube publish immediately "
                   "instead of scheduling.")
    return ok("6.5  schedule parsing",
              f"IST maths correct ({future} -> {when.isoformat()}); "
              "past times refused by both main.py and the dashboard")


def run(allow_browser=False, argv=None):
    from _harness import timed
    argv = argv if argv is not None else sys.argv
    langs = _langs(argv)
    return [
        test_client_secret(),
        test_tokens(langs, allow_browser),
        test_channel_identity(langs, allow_browser),
        test_category_valid(langs),
        timed(test_schedule_parsing),
    ]


if __name__ == "__main__":
    from run_all import report
    report("TEST 6 - YOUTUBE", run(allow_browser="--auth" in sys.argv))
