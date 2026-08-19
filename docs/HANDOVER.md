# 🏁 Toto & Mimi: Official Handover & Deployment Guide

Your production environment for **totomimi.com** is now fully provisioned and ready for activation on your AWS Lightsail server.

## 🌍 Infrastructure Details
- **Domain:** `totomimi.com` (GoDaddy)
- **Static IP:** `35.154.47.136` (AWS Lightsail)
- **Platform:** Ubuntu 24.04 LTS (4GB RAM)

## 🚀 One-Command Production Deployment
I have created a specialized script that automates the entire server setup (Nginx, SSL, Python Environment, Database, and Systemd Service).

1. **SSH into your Lightsail instance.**
2. **Clone your repository** to `/srv/toto/app`.
3. **Execute the deployment:**
   ```bash
   cd /srv/toto/app
   sudo ./toto/deploy/full_deploy.sh
   ```

## 🔐 Security Configuration
- **MFA Required:** After your first login, navigate to **Settings > Security & MFA** to enroll your device.
- **Audit Logs:** Every admin action and login attempt is logged and cryptographically signed.
- **Active Sessions:** You can view and revoke all active login sessions directly from the dashboard.

## 📅 Next Steps to Complete Your Setup
1. [ ] **GoDaddy DNS:** Ensure the `A` record for `totomimi.com` points to `35.154.47.136`.
2. [ ] **YouTube Connection:** Link your channel in the dashboard to start Stage 0 (Retention Monitoring).
3. [ ] **MFA Setup:** Secure your admin account with TOTP (Google Authenticator).
4. [ ] **Health Check:** Monitor `/api/health/live` to ensure 100% uptime.

---
*Signed, Lovable AI Agent (2026)*
