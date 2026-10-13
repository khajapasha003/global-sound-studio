# Toto & Mimi — Live చేయడానికి మీరు చేయాల్సిన పనులు (Step by Step)

> **ముఖ్యమైన update (2 అక్టోబర్ 2026):** totomimi.com server ఇప్పటికే
> `toto/deploy/lightsail/deploy.sh` తో setup అయ్యింది (services: `toto-api`, `toto-web`;
> keys: `/etc/toto.env`, `/etc/toto-web.env`; database: `/srv/toto/app/toto/totomimi.db`).
> కింద Step 3–6 లో ఉన్న `full_deploy.sh`, `/srv/toto/toto.env`, `TOTO_DB=/srv/toto/data/...` వాడకండి.
> Code update కోసం: `bash /srv/toto/app/toto/deploy/lightsail/deploy.sh`.
> Logs: `sudo journalctl -u toto-api -n 100 --no-pager`. Admin password reset:
> `cd /srv/toto/app/toto && PYTHONPATH=/srv/toto/app/toto:/srv/toto/app /srv/toto/venv/bin/python -m app.auth passwd you@example.com`.
> **Keys పెట్టడానికి nano అవసరం లేదు:** `bash /srv/toto/app/toto/deploy/lightsail/setup_keys.sh`
> (Gemini key, Telegram token, chat id అడిగి, live test చేసి save చేస్తుంది, తర్వాత server మొత్తం check చేస్తుంది).
> ఏమీ మార్చకుండా check మాత్రమే: `bash /srv/toto/app/toto/deploy/lightsail/setup_keys.sh --check`.

Code పని అంతా పూర్తైంది (వివరాలు `docs/CURRENT_STATUS.md` లో ఉన్నాయి).
ఇక్కడ ఉన్నవి **మీరు మాత్రమే చేయగల పనులు**: accounts, keys, server, domain.
క్రమంలో ఒక్కొక్కటి చేయండి. Commands ఇంగ్లీష్ లోనే ఉన్నాయి, అవి copy చేసి paste చేయండి.

Live అయ్యాక ఇలా పని చేస్తుంది:

```
totomimi.com ─▶ AWS Lightsail server (Ubuntu 24.04, Mumbai, 4 GB)
                 nginx (HTTPS)
                   ├── /api/*  → Python backend (port 8000): login, database, video render, YouTube upload
                   └── మిగతావి → Website + Dashboard (port 3000)
```

---

## Step 0 — ముందు భద్రత (10 నిమిషాలు, తప్పనిసరి)

1. **Supabase secret key మార్చండి.** పాత `toto/deploy/toto.env.example` file లో ఒక
   `SUPABASE_SERVICE_ROLE_KEY=sb_secret_...` key git లో commit అయ్యింది. File నుండి తీసేశాను, కానీ
   git history లో ఇంకా ఉంది. ఈ key తో database మొత్తం చదవొచ్చు, మార్చొచ్చు.
   Lovable → Project → Cloud → Supabase settings → API keys లో ఆ secret key ని **revoke / rotate** చేయండి.
2. **పాత API keys అన్నీ మార్చండి.** Chat లో గానీ screenshot లో గానీ ఎప్పుడైనా కనిపించిన keys
   (Anthropic, Leonardo, Kling, Telegram). ఇకపై Leonardo/Kling వాడకపోతే ఆ keys delete చేస్తే చాలు.

---

## Step 1 — API keys సిద్ధం చేసుకోండి (ఒక notepad లో రాసి పెట్టుకోండి)

**తక్కువ ఖర్చు setup (default):** Leonardo, Kling అవసరం లేదు. Suno కూడా అవసరం లేకుండా చేయొచ్చు (కింద చూడండి).

| Key | ఎక్కడ తీసుకోవాలి | దేనికి |
|---|---|---|
| `GEMINI_API_KEY` | **aistudio.google.com → Get API key** (మీ Google account తో) | Lyrics + scene plan, scene images |
| `TELEGRAM_BOT_TOKEN` | Telegram లో **@BotFather** → `/newbot` | Alerts, password reset codes, render preview |
| `TELEGRAM_CHAT_ID` | మీ bot కి "hi" పంపి, **@userinfobot** కి message చేస్తే మీ id వస్తుంది | పై messages మీకే రావడానికి |

**ముఖ్యమైన విషయం:** మీ **Google AI Pro (Gemini app) subscription API calls కి pay చేయదు.**
App subscription వేరు, API key వేరు. API key కి సొంతంగా **free daily quota** ఉంటుంది.
అది సరిపోకపోతే AI Studio లో ఆ key project కి billing on చేయాలి. AI Pro తో వచ్చే నెలకు $10 Google Cloud credits ని
Google Developer Program portal లో activate చేసుకోవచ్చు. ఆ credits ఈ billing కి వాడుకోవచ్చు.

### ఏ step కి ఏ tool, ఎంత ఖర్చు (ఒక 11-scene video కి, సుమారు)

| Step | Default (తక్కువ ఖర్చు) | ఖర్చు | Paid option (toto.env లో మార్చొచ్చు) |
|---|---|---|---|
| Lyrics + plan | Gemini (`gemini-flash-latest`) | Free quota లో ₹0 | Claude (`LLM_PROVIDER=claude`) |
| Scene images | Gemini image (`gemini-3.1-flash-image`), character sheet reference తో | Free quota లోపల ₹0; దాటితే ~$0.04/image, అంటే ~$0.45 (~₹40)/video | Leonardo (`IMAGE_PROVIDER=leonardo`) |
| Animated clips | **Ken Burns** (server లోనే zoom/pan, ffmpeg) | **₹0, ఎప్పటికీ** | Kling (`VIDEO_PROVIDER=kling`), నిజమైన character motion, ఖరీదు ఎక్కువ |
| Song | మీరు Suno లో చేసి upload (manual) | Suno Pro $10/నెల | **Lyria 3.5** (`SONG_PROVIDER=lyria`), ~$0.08 (~₹7)/song, automatic |

**Song గురించి నిజాయితీగా:**
- **Suno free plan songs ని monetized YouTube లో వాడకూడదు.** Free plan కి commercial license లేదు, తర్వాత upgrade చేసినా పాత free songs commercial కావు. Monetize చేయాలంటే Suno Pro ($10/నెల) కావాలి.
- **Lyria (Google) తెలుగు ని officially support చేయదు.** English, Hindi, ఇంకొన్ని భాషలు మాత్రమే support అవుతాయి. తెలుగు పాడితే accent తో వస్తుంది.
- **కాబట్టి:** తెలుగు videos కి Suno Pro మంచిది. ఒకసారి `SONG_PROVIDER=lyria` పెట్టి ఒక test song వినండి; నచ్చితే Lyria తో Suno ఖర్చు కూడా పోతుంది. English/Hindi videos కి Lyria బాగా సరిపోతుంది.

ప్రతి account లో **spending limit / budget alert** పెట్టండి.

---

## Step 2 — YouTube permission (మీ PC లో, ఒక్కసారే)

Server కి browser లేదు, అందుకే YouTube login మీ PC లో చేసి ఒక token file తయారు చేస్తాం.

1. console.cloud.google.com → కొత్త project → **YouTube Data API v3** enable చేయండి.
2. **OAuth consent screen** → External → app name "Toto Mimi" → మీ Gmail ని test user గా add చేయండి.
   తర్వాత **"Publish app" (In production)** నొక్కండి. Testing mode లో ఉంటే token 7 రోజుల్లో expire అవుతుంది.
   (Google "unverified app" warning చూపిస్తుంది. మీ సొంత channel కి వాడుతున్నారు కాబట్టి "Advanced → Continue" నొక్కితే చాలు.)
3. Credentials → Create credentials → **OAuth client ID** → Application type **Desktop app**
   → JSON download చేసి `client_secret.json` అని పేరు పెట్టండి.
4. మీ PC లో (Python ఉండాలి), repo folder లో:
   ```
   pip install google-auth-oauthlib
   python toto/scripts/youtube_authorise.py client_secret.json
   ```
   Browser open అవుతుంది → మీ single **Toto & Mimi YouTube channel** ఉన్న Google account తో login → Allow.
   `toto/token.json` file తయారవుతుంది. ఇది Telugu, English, Hindi, Tamil localized uploads అన్నింటికీ పనిచేస్తుంది; నాలుగు channels అవసరం లేదు. దీన్ని Step 7 లో dashboard లో upload చేస్తారు.
   ఈ file ఒక password లాంటిది: ఎవరికీ పంపకండి, git లో పెట్టకండి.

---

## Step 3 — AWS Lightsail server create చేయండి

1. lightsail.aws.amazon.com → **Create instance**
   - Region: **Mumbai (ap-south-1)**
   - Platform: Linux/Unix → Blueprint: **OS Only → Ubuntu 24.04 LTS**
   - Plan: **4 GB RAM / 2 vCPU / 80 GB SSD** (videos server లోనే render అవుతాయి కాబట్టి; నెలకు సుమారు $24, screen లో price చూసి confirm చేయండి)
   - Name: `totomimi`
2. Instance → **Networking** tab:
   - **Create static IP** → ఈ instance కి attach చేయండి. ఈ IP ని రాసి పెట్టుకోండి (ఉదా: `13.233.x.x`).
   - IPv4 Firewall: **SSH 22, HTTP 80, HTTPS 443** మాత్రమే ఉండాలి. HTTPS లేకపోతే "Add rule → HTTPS" చేయండి.
3. AWS Billing → **Budgets** → monthly budget alert పెట్టండి (ఉదా: $40).

---

## Step 4 — GoDaddy DNS

GoDaddy → My Products → totomimi.com → **DNS**:

| Type | Name | Value | TTL |
|---|---|---|---|
| A | `@` | మీ Lightsail static IP | 600 |
| CNAME | `www` | `@` | 600 |

- పాత `A @` records ("Parked" లేదా వేరే IP) ఉంటే **delete** చేయండి. ఒక్కటే A record ఉండాలి.
- Domain **Forwarding** on లో ఉంటే off చేయండి.
- 10–30 నిమిషాలు wait చేయండి. Check: మీ PC లో `ping totomimi.com` మీ IP చూపించాలి.

---

## Step 5 — Code ని server కి తీసుకెళ్ళండి

ముందు ఈ branch (`ccr-dd4c21a8-hjm63a`) ని GitHub లో **main లోకి merge** చేయండి (Pull Request → Merge).

Lightsail → instance → **Connect using SSH** (browser terminal). ఈ commands ఒక్కొక్కటి paste చేయండి:

```bash
# 1) Read-only GitHub access కోసం ఒక key
ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub
```

చివరి command చూపించిన line copy చేసి GitHub → repo `global-sound-studio` → **Settings → Deploy keys → Add deploy key**
లో paste చేయండి (Title: lightsail, "Allow write access" **tick చేయకండి**).

```bash
# 2) Code download
sudo mkdir -p /srv/toto && sudo chown ubuntu:ubuntu /srv/toto
ssh-keyscan github.com >> ~/.ssh/known_hosts
git clone git@github.com:khajapasha003/global-sound-studio.git /srv/toto/app
```

---

## Step 6 — ఒక్క command తో install

```bash
cd /srv/toto/app
sudo bash toto/deploy/full_deploy.sh
```

మొదటిసారి 10–15 నిమిషాలు పడుతుంది. ఇది ఇవన్నీ చేస్తుంది: Node 22, Python, ffmpeg, nginx, website build,
backend, swap memory, services (reboot అయినా మళ్ళీ start అవుతాయి), nightly database backup.

చివర్లో "Created /srv/toto/toto.env" అని చెప్తుంది. ఇప్పుడు keys పెట్టండి:

```bash
nano /srv/toto/toto.env
```

Step 1 లో తీసుకున్న keys `=` తర్వాత paste చేయండి. `AUTH_LOG_SECRET` ఇప్పటికే fill అయి ఉంటుంది, దాన్ని మార్చకండి.
Save: `Ctrl+O`, `Enter`, `Ctrl+X`.

HTTPS certificate కోసం మీ email తో మళ్ళీ run చేయండి (Step 4 DNS పని చేస్తేనే certificate వస్తుంది):

```bash
sudo CERT_EMAIL=you@gmail.com bash toto/deploy/full_deploy.sh
```

మీ admin login create చేయండి (password 12+ characters, రెండుసార్లు అడుగుతుంది):

```bash
cd /srv/toto/app
git pull --ff-only origin main
bash /srv/toto/app/toto/deploy/lightsail/create_admin.sh you@gmail.com
```

The helper reads only `TOTO_DB` from `/etc/toto.env`, the environment file used by
`toto-api`. It refuses to create an account if that database file is missing, so it
cannot silently create a user in a new/empty database. Enter the password in the
terminal prompt; never put it in the command or send it in chat.

Check:

```bash
bash /srv/toto/app/toto/deploy/smoke.sh https://totomimi.com
```

అన్నీ `PASS` రావాలి.

---

## Step 7 — Dashboard లో setup (browser లో)

1. **https://totomimi.com/auth** → మీ email + password తో login.
2. **Security & 2FA** → "Turn on 2FA" → Google Authenticator తో QR scan → code enter.
   Backup codes ఒక చోట రాసి పెట్టుకోండి.
3. **Admin Settings** → "Lightsail static IP" లో మీ IP పెట్టి Save చేయండి (DNS check కోసం).
4. **YouTube & Sync** → **Upload token** → Step 2 లో చేసిన `toto/token.json` select చేయండి. ఇది ఒకే channel authorization; నాలుగు languages లో localized videos అదే channel కి వెళ్తాయి.
5. **Setup Checklist** tab → అన్నీ green ✓ అయ్యాయో చూడండి. Red ఉన్నదానికి పక్కనే ఏం చేయాలో రాసి ఉంటుంది.
6. **System Health** → "Run Smoke Test" → అన్నీ OK రావాలి.

---

## Step 8 — Autopilot on చేయండి (ఇక రోజూ Telegram మాత్రమే)

Telegram లో మీ bot కి **`/resume`** పంపండి (లేదా dashboard → **Autopilot** → Start). అంతే.

### Autopilot ఏం చేస్తుంది (ప్రతి నిమిషం check చేస్తుంది)
1. **Topic:** Channel theme ప్రకారం Gemini కొత్త పాట idea ఇస్తుంది. పాత topics repeat కావు. Gemini key లేకపోయినా built-in 30 topics list నుండి తీసుకుంటుంది.
2. **Lyrics + scene plan** రాస్తుంది.
3. **Song:**
   - `SONG_PROVIDER=manual` అయితే, Telegram కి lyrics + style పంపుతుంది. మీరు Suno లో song చేసి, ఆ lyrics message కి **reply గా MP3 పంపండి** (20 MB లోపు; WAV వద్దు).
   - `SONG_PROVIDER=lyria` అయితే song కూడా automatic గా తయారవుతుంది.
4. **Render:** Images (Gemini) → clips (server లో, free) → video → thumbnail → 3 shorts.
5. **Telegram review:** Thumbnail, 480p preview video, మూడు buttons వస్తాయి:
   - **✅ Approve:** Next free slot తీసుకుంటుంది. `YOUTUBE_API_AUDITED=1` ఉండి, shared channel OAuth token ఉన్నప్పుడు server YouTube కి upload చేసి schedule చేస్తుంది. ఆ సమయానికి public అవుతుంది; వెంటనే కాదు.
     Audit flag లేదా token లేకపోతే bot Telegram లో upload pack పంపుతుంది; మీరు YouTube Studio లో manually upload/schedule చేయాలి.
   - **🔁 Redo visuals:** అదే song తో కొత్త images, clips render చేస్తుంది.
   - **❌ Reject:** వదిలేసి, కొత్త topic మొదలుపెడుతుంది.
6. **Upload:** Automated upload లో "AI content" disclosure, "Made for kids" set అవుతాయి. Automated path విజయవంతమైతే Telegram లో YouTube link వస్తుంది. Manual upload pack వచ్చినప్పుడు YouTube Studio లో audience, altered-content disclosures, title, thumbnail, schedule verify చేసి upload చేయాలి.
7. **ప్రతి రోజు:** Subscribers, views, 30-second retention YouTube Analytics నుండి automatic గా వస్తాయి. 35% దాటితే Telegram లో "Stage 1 unlocked" message వస్తుంది.

### Telegram commands
| Command | ఏం చేస్తుంది |
|---|---|
| `/status` | ఇప్పుడు ఏం జరుగుతోంది, ఎన్ని videos pipeline లో ఉన్నాయి |
| `/slots` | తర్వాతి publish times |
| `/pause` / `/resume` | కొత్త videos ఆపడం / మళ్ళీ మొదలుపెట్టడం (approve చేసినవి upload అవుతూనే ఉంటాయి) |
| `/topic Bathukamma flowers song` | మీ idea ని queue లో పెడుతుంది (తర్వాతి video అదే అవుతుంది) |
| `/make` లేదా `/make Bathukamma song` | ఇప్పుడే కొత్త video మొదలుపెడుతుంది (daily limit దాటి; budget మాత్రం check చేస్తుంది) |
| `/cost` | ఈ నెల Gemini ఖర్చు, ప్రతి video ఖర్చు, ఇంకా ఎన్ని videos కి budget ఉంది |
| `/budget 60` | నెల budget ($). 50%, 80%, 100% దాటితే Telegram alert; 100% దాటితే కొత్త videos ఆగిపోతాయి |
| `/credits 10` | AI Studio → Billing లో కనిపించే prepaid balance. ప్రతి call ఖర్చు దాని నుండి తీసేస్తుంది; ఒక video కి సరిపోకపోతే మొదలుపెట్టదు, తక్కువైతే ముందే alert |
| `/voice` | Channel పాత song (MP3) ఒకసారి పంపితే, కొత్త songs అదే voice లో చేసి compare చేస్తుంది |
| `/songs auto` / `/songs suno` | Songs automatic (Lyria) లేదా మీరు Suno లో చేసి MP3 పంపడం |
| `/retry` | Fail / ఆగిపోయిన video ని మళ్ళీ మొదలుపెడుతుంది (ఇప్పటికే చేసినవి మళ్ళీ pay చేయదు) |

### ఖర్చు control (default, dashboard → Autopilot లో మార్చుకోవచ్చు)
- **Publish slots:** Mon, Wed, Fri సాయంత్రం 6:00 IST (వారానికి 3 videos).
- **రోజుకు గరిష్టం 1 కొత్త render.**
- **Pipeline లో గరిష్టం 3 videos** (review లో ఉన్నవి, schedule అయినవి కలిపి). మీరు approve చేయకపోతే ఇంకా కొత్తవి తయారు చేయదు, కాబట్టి డబ్బు వృథా కాదు.
- **Fail అయితే:** Google limit (429), credits (402, top-up తర్వాత), server restart వల్ల ఆగితే bot తనే continue చేస్తుంది ("🔁 Continuing #N by itself", రోజుకు గరిష్టం 3 సార్లు). నిజమైన తప్పు అయితే (ఉదా: quality check fail) Telegram లో **🔁 Retry** button వస్తుంది; మీరు నొక్కే వరకు మళ్ళీ try చేయదు.
- **Quality gates (automatic):** song ని Gemini విని Telugu clarity, channel voice score ఇస్తుంది (బాగోలేకపోతే 3 సార్లు వరకు కొత్త song; అయినా బాగోలేకపోతే pictures కి pay చేయకుండా ఆగుతుంది). ప్రతి first frame ని character sheet తో compare చేసి, తేడా ఉంటే ఒకసారి మళ్ళీ గీస్తుంది. చివరి video కి length, sound, loudness (-14 LUFS), black/frozen frames, lyric sync check; FAIL అయితే review కి రాదు.
- **Prepaid credits (Gemini "Prepay"):** balance $0 అయితే Google ప్రతి call ని `402 ... prepayment credits are depleted` తో ఆపేస్తుంది. Bot ఒకసారి 🛑 alert పంపి కొత్త videos ఆపుతుంది. Top-up: aistudio.google.com → **Billing** → **Buy credits** (minimum $5; auto-reload OFF ఉంచితే అంతకంటే ఎక్కువ Google తీసుకోదు) → Telegram లో `/credits <balance>` → `/check` (✅ అయితే) → `/retry`.
- **Google daily limit (429, ⏳):** ప్రతి model కి రోజుకు ఇన్ని requests అని Google limit ఉంటుంది (మీ limits: aistudio.google.com/rate-limit). అది అయిపోతే bot "⏳ #N paused for today" అని చెప్పి, midnight Pacific time (IST మధ్యాహ్నం 12:30, నవంబర్–మార్చి లో 1:30) తర్వాత ఆ video ని తనే continue చేస్తుంది. అప్పటికే తయారైన shots మళ్ళీ pay చేయదు. మీరు ఏమీ చేయనక్కర్లేదు.
- **YouTube API audit and authorization:** Google API audit approval ఒక్కటే సరిపోదు. Automated publishing కోసం `/etc/toto.env` లో `YOUTUBE_API_AUDITED=1` ఉండాలి, అలాగే single channel కి shared OAuth token dashboard → YouTube & Sync లో ఉండాలి. మీరు audit approval పొందినట్టు చెప్పారు; server flag మరియు token status ను Setup Checklist/YouTube & Sync లో verify చేయండి. ఏదైనా లేకపోతే Approve చేసినప్పుడు bot Telegram upload pack పంపుతుంది లేదా explicit error ఇస్తుంది. Upload విజయవంతమైతే YouTube link వస్తుంది; scheduled time వచ్చినప్పుడే public అవుతుంది. Audit approval లేని API project ద్వారా video publish చేయడానికి ప్రయత్నించకండి.
- **Shorts:** ప్రతి video కి 3 Shorts (song లో వేర్వేరు భాగాలు), video తర్వాతి రోజు నుండి 07:30 / 17:30 IST కి.
- **Instagram + Facebook Reels:** social autopublishing is disabled by default (`SOCIAL_AUTOPUBLISH=0`) to honor the human-approval publishing policy. Meta credentials alone do not enable posting. The existing agent controls are prototypes, not live SEO/AEO or marketing automation; do not enable them until an approval-gated workflow is implemented and tested.
- **Veo limit:** Google రోజుకు 10 Veo shots ఇస్తుంది; కొత్త video కి గరిష్టం 9 shots, కాబట్టి ఒక video ఒక రోజులో పూర్తవుతుంది.
- **AI Studio spend cap:** aistudio.google.com → **Spend** → **Monthly spend cap** → **Edit spend cap** లో కూడా limit పెట్టండి (Google ~10 నిమిషాల ఆలస్యంతో ఆపుతుంది).

### మీ రోజువారీ పని
Telegram లో వచ్చిన preview చూసి **Approve / Redo / Reject** నొక్కడం. Manual song mode లో అయితే Suno MP3 reply గా పంపడం కూడా. ఇంకేమీ లేదు.

---

## తర్వాత code update వచ్చినప్పుడు

```bash
cd /srv/toto/app && git pull && sudo bash toto/deploy/full_deploy.sh
```

Render జరుగుతుంటే update ఆపదు (render వేరే process లో నడుస్తుంది).

## ఏదైనా పని చేయకపోతే

| సమస్య | Command / చోటు |
|---|---|
| Backend logs | `journalctl -u toto -n 100 --no-pager` |
| Website logs | `journalctl -u toto-web -n 100 --no-pager` |
| Restart | `sudo systemctl restart toto toto-web` |
| Render fail | Dashboard → Video Pipeline → card → job log |
| Password మర్చిపోయారు | Login page → "Forgot your password?" → Telegram లో code వస్తుంది |
| Telegram లేకపోతే password reset | `cd /srv/toto/app/toto && sudo -u ubuntu env TOTO_DB=/srv/toto/data/totomimi.db /srv/toto/venv/bin/python -m app.auth passwd <email>` |
| Backups | `/srv/toto/backups/` (ప్రతి రాత్రి 2:30, 14 రోజులు ఉంటాయి) |

## Lovable గురించి

- Lovable editor లో website preview బాగానే పని చేస్తుంది, కానీ **dashboard అక్కడ పని చేయదు** (backend Lightsail లోనే ఉంది). ఇది సహజమే.
- Lovable లో totomimi.com ని connect **చేయకండి**. Domain Lightsail కే point అవ్వాలి.
- Website signup / newsletter ఇంకా Lovable Cloud Supabase నే వాడుతున్నాయి. Admin dashboard login దానికి సంబంధం లేదు.
