import os
import json
import secrets
from fastapi import Request, HTTPException
from jose import jwt, JWTError
from app import auth, db

# These should be in your /etc/toto.env or environment
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET") 

async def get_current_user(request: Request):
    """
    Middleware/Dependency to validate either a FastAPI session OR a Supabase JWT.
    """
    # 1. Check for FastAPI Session Cookie
    session_token = request.cookies.get(auth.SESSION_COOKIE)
    if session_token:
        session = auth.session_for(session_token)
        if session:
            user = auth.get_user_by_id(session["user_id"])
            if user:
                return user

    # 2. Check for Supabase Authorization Header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        if SUPABASE_JWT_SECRET:
            try:
                payload = jwt.decode(token, SUPABASE_JWT_SECRET, algorithms=["HS256"], audience="authenticated")
                email = payload.get("email")
                if email:
                    # Only people who already have a local account get in. Anyone
                    # can sign in to Supabase with Google, so a valid Supabase token
                    # alone must not create an account (let alone an admin one).
                    # Add users with: python -m app.auth create-admin
                    user = auth.get_user(email)
                    if user:
                        return user
            except JWTError:
                pass

    raise HTTPException(status_code=401, detail="Unauthorized")
