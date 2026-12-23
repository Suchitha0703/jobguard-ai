import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    # A random key is generated if SECRET_KEY is missing. Sessions then reset on every restart.
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Local development runs over plain http, so Secure is off by default.
    # Set COOKIE_SECURE=1 in .env when the app is served over HTTPS.
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"

    WTF_CSRF_TIME_LIMIT = 3600
    MAX_CONTENT_LENGTH = 256 * 1024

    DATABASE = os.getenv("DATABASE_PATH") or str(BASE_DIR / "database" / "jobguard.db")

