# Plan: AWS Infrastructure & Deployment Guide

Provide the user with a definitive guide for AWS Lightsail instance creation, memory/CPU requirements, and GoDaddy configuration.

## Proposed Improvements

### 1. Documentation
- Create a user-friendly `docs/aws_instance_guide.md` with clear steps (Already drafted).
- Update the main deployment runbook to reflect the 4GB RAM requirement for FFmpeg.

### 2. Deployment Scripts
- Ensure all scripts in `toto/deploy/` are consistent with the Ubuntu 24.04 blueprint.

## Technical Details
- **Instance Blueprint:** Ubuntu 24.04 LTS.
- **Resources:** 4GB RAM, 2 vCPUs, 80GB SSD.
- **DNS:** GoDaddy A record setup for `totomimi.com`.
- **SSL:** Nginx + Certbot automation.
