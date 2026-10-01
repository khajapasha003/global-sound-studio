#!/bin/bash
# toto/deploy/check_status.sh

echo "--- Checking DNS ---"
echo "Your server IP is: 35.154.47.136"
echo "DNS for totomimi.com points to:"
dig +short totomimi.com
echo "DNS for www.totomimi.com points to:"
dig +short www.totomimi.com

echo ""
echo "--- Checking Port 8000 (Backend) ---"
sudo lsof -i :8000

echo ""
echo "--- Checking Nginx Config ---"
sudo nginx -t

echo ""
echo "--- Backend Logs ---"
sudo journalctl -u toto.service -n 20 --no-pager
