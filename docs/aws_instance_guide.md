# Infrastructure and AWS Instance Plan

This plan provides the exact hardware, software, and configuration requirements for deploying **totomimi.com** on AWS Lightsail, as requested.

## 1. AWS Lightsail Instance Selection
Based on the project's requirements (FastAPI backend + FFmpeg rendering), here is the recommended configuration:

- **Platform:** Linux/Unix
- **Blueprint:** **Ubuntu 24.04 LTS** (Essential for latest security and library support)
- **Instance Plan (Memory/CPU):**
  - **Standard:** $20/month plan (**4 GB RAM, 2 vCPUs, 80 GB SSD**).
  - *Why:* FFmpeg video generation is CPU and RAM intensive. 2GB is the absolute minimum, but 4GB prevents out-of-memory crashes during heavy rendering tasks.
- **Region:** `ap-south-1` (Mumbai) is recommended for best latency in your region.

## 2. Step-by-Step Configuration Guide

### Step 1: Instance Creation & Static IP
1. Log in to the [AWS Lightsail Console](https://lightsail.aws.amazon.com/).
2. Click **Create instance**.
3. Select **OS Only** -> **Ubuntu 24.04 LTS**.
4. Choose the **4 GB RAM** plan.
5. Once created, go to the **Networking** tab and click **Create static IP**. 
6. Attach this static IP to your new instance. (This ensures your IP doesn't change when you reboot).

### Step 2: Firewall Settings
In the **Networking** tab, ensure the following ports are open:
- **SSH (22):** Restrict to your own IP for security.
- **HTTP (80):** Open to all (for initial connection and Certbot).
- **HTTPS (443):** Open to all (for secure production traffic).

### Step 3: GoDaddy DNS Setup
Based on your uploaded screenshot, configure your GoDaddy DNS records:
1. **A Record:** 
   - Type: `A`
   - Name: `@`
   - Data: `[YOUR_AWS_STATIC_IP]`
2. **CNAME Record:**
   - Type: `CNAME`
   - Name: `www`
   - Data: `totomimi.com`

### Step 4: Software Stack Installation
Run these commands inside your instance terminal:
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-venv python3-pip nginx ffmpeg git certbot python3-certbot-nginx
```

## Technical Details
- **Backend Service:** Uvicorn (FastAPI) running as a `systemd` service.
- **Reverse Proxy:** Nginx handling SSL termination.
- **SSL:** Let's Encrypt certificates managed by Certbot.
- **Security:** UFW (Uncomplicated Firewall) enabled on the server.
