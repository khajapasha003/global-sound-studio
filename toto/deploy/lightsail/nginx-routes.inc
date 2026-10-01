# Shared routing for nginx-http.conf and nginx-https.conf.
#   /api/public/*  -> website (Stripe webhook, health check)
#   /api/*         -> FastAPI backend
#   everything else -> website

proxy_http_version 1.1;
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;

location /api/public/ {
    proxy_pass http://127.0.0.1:3000;
}

# The only unauthenticated write on the backend: rate limit it.
location = /api/auth/login {
    limit_req zone=toto_login burst=5 nodelay;
    proxy_pass http://127.0.0.1:8000;
}

location /api/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_read_timeout 300s;
}

location / {
    proxy_pass http://127.0.0.1:3000;
}
