import os
from urllib.parse import urlparse


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required demo environment variable is missing: {name}")
    return value


DEMO_MODE = required_env("DEMO_MODE").lower() == "true"

if not DEMO_MODE:
    raise RuntimeError("Public demo is disabled. Set DEMO_MODE=true explicitly.")

DEMO_DATABASE_URL = required_env("DEMO_DATABASE_URL")
DEMO_JWT_SECRET_KEY = required_env("DEMO_JWT_SECRET_KEY")
DEMO_USER_EMAIL = required_env("DEMO_USER_EMAIL").lower()
DEMO_FRONTEND_URL = required_env("DEMO_FRONTEND_URL").rstrip("/")

if len(DEMO_JWT_SECRET_KEY) < 32:
    raise RuntimeError("DEMO_JWT_SECRET_KEY must contain at least 32 characters.")

parsed_database_url = urlparse(DEMO_DATABASE_URL)

if parsed_database_url.scheme not in {"postgres", "postgresql", "postgresql+psycopg"}:
    raise RuntimeError("The public demo requires a dedicated PostgreSQL database.")

if parsed_database_url.hostname in {"localhost", "127.0.0.1", "::1", "host.docker.internal"}:
    raise RuntimeError("The public demo cannot connect to a local database.")

if "@" not in DEMO_USER_EMAIL or "." not in DEMO_USER_EMAIL.rsplit("@", 1)[-1]:
    raise RuntimeError("DEMO_USER_EMAIL must be a valid email address.")

if not DEMO_FRONTEND_URL.startswith("https://"):
    raise RuntimeError("DEMO_FRONTEND_URL must use HTTPS.")

# Set the existing application's configuration before importing app modules.
os.environ["DATABASE_URL"] = DEMO_DATABASE_URL
os.environ["JWT_SECRET_KEY"] = DEMO_JWT_SECRET_KEY
os.environ["JWT_ACCESS_TOKEN_EXPIRE_MINUTES"] = "15"
os.environ["FRONTEND_URL"] = DEMO_FRONTEND_URL
os.environ["APP_ENV"] = "production"
os.environ["DEBUG"] = "false"
