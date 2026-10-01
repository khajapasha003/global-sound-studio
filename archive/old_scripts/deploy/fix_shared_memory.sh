#!/bin/bash
# Toto & Mimi: Nginx Shared Memory Fixer
# Resolves: "zero size shared memory zone 'login'" error

set -e

echo "--- Toto & Mimi: Nginx Shared Memory Fixer ---"

# The error occurs because Nginx is configured to use a 'login' limit_req_zone
# but it hasn't been defined in the http block of nginx.conf.

NGINX_CONF="/etc/nginx/nginx.conf"

if ! grep -q "limit_req_zone .* zone=login:" "$NGINX_CONF"; then
    echo "Defining 'login' shared memory zone in $NGINX_CONF..."
    
    # We need to insert the limit_req_zone definition inside the http { ... } block
    # A safe place is right before the include /etc/nginx/conf.d/*.conf; line
    sudo sed -i '/include \/etc\/nginx\/conf.d\/\*.conf;/i \    # Rate limiting for auth endpoints\n    limit_req_zone $binary_remote_addr zone=login:10m rate=1r/s;' "$NGINX_CONF"
fi

# Also check site-specific configs for any missing zones
echo "Checking for 'login' zone usage in site configs..."
if grep -r "limit_req zone=login" /etc/nginx/sites-enabled/ | grep -q "."; then
    echo "Found 'login' zone usage. Ensuring Nginx can start..."
fi

# Test and reload
echo "Testing Nginx configuration..."
sudo nginx -t

echo "Reloading Nginx..."
sudo systemctl restart nginx

echo "--- Shared memory fix complete! ---"
