# 🚀 Toto & Mimi: Step-by-Step Deployment (Updated for PAT)

Based on your terminal screenshot, GitHub is asking for a **Personal Access Token (PAT)** because they no longer accept regular passwords for command-line `git` commands.

### 1. Generate a GitHub PAT (If you don't have one)
1. Go to GitHub **Settings** > **Developer settings** > **Personal access tokens** > **Tokens (classic)**.
2. Click **Generate new token (classic)**.
3. Name it "Lightsail", select **`repo`** scope, and click **Generate**.
4. **Copy the token.** You will use this instead of your password.

---

### 2. Fix the Git "Origin/Main" Error
Run these commands exactly in your Lightsail terminal to link the code properly:

```bash
# 1. Go to the app folder
cd /srv/toto/app

# 2. Reset the remote (using your username: khajapasha003)
# When it asks for password, PASTE THE TOKEN you created above.
git remote remove origin
git remote add origin https://github.com/khajapasha003/TotoAndMimi.git
git fetch origin main

# 3. Force the branch to match GitHub's main
git checkout -B main origin/main
```

---

### 3. Setup the Project
Once the code is pulled, run these:

```bash
# 1. Create the environment file
nano /srv/toto/app/toto.env
```
*Paste your API keys (Anthropic, Supabase, etc.) and press `Ctrl+O` then `Ctrl+X`.*

```bash
# 2. Run the deployment master script
chmod +x toto/deploy/full_deploy.sh
sudo ./toto/deploy/full_deploy.sh
```

---

### 4. Create Your Login
You need a username and password to enter the dashboard:
```bash
source .venv/bin/activate
python3 -m app.auth create-admin
```

---

### 5. Verify
- **Public Site**: `https://totomimi.com`
- **Control Center**: `https://totomimi.com/dashboard`

If you get stuck, run `git remote -v` and send me the result.

