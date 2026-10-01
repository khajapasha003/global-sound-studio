# 🚀 Toto & Mimi: Step-by-Step Deployment (ULTIMATE FIX)

The error in your screenshot happened because GitHub needs a **Token**, not your password. Once we fix that, everything will work.

### 1. The ONLY Way to Fix GitHub (PAT Token)
GitHub blocked passwords in 2021. You **must** use a Token:
1. Go to [GitHub Token Settings](https://github.com/settings/tokens).
2. Click **Generate new token (classic)**.
3. Select the **`repo`** checkbox.
4. Click **Generate** and **COPY THE TOKEN**.

---

### 2. Run These Commands (One by One)
Copy and paste these into your AWS terminal:

```bash
# A. Go to the folder
cd /srv/toto/app

# B. Fix the link to your code
git remote remove origin
git remote add origin https://github.com/khajapasha003/TotoAndMimi.git

# C. Pull the code (WHEN IT ASKS FOR PASSWORD, PASTE YOUR TOKEN)
git fetch origin main
git checkout -B main origin/main
```

---

### 3. Final Setup
Now that the code is there, finish the install:

```bash
# 1. Create the settings file (Put your keys here)
nano toto.env
# (Paste keys, then press Ctrl+O, Enter, Ctrl+X)

# 2. Start everything
chmod +x toto/deploy/full_deploy.sh
sudo ./toto/deploy/full_deploy.sh
```

### 4. Create Your Dashboard Password
```bash
source .venv/bin/activate
python3 -m app.auth create-admin
```

**Site will be live at:** `https://totomimi.com`

*If "fetch" fails, it means the Token was not copied correctly. Double check the Token!*