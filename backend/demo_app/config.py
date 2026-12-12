import ipaddress
import os
from urllib.parse import urlparse


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required demo environment variable is missing: {name}")
    return value


def normalize_hostname(value: str) -> str:
    return value.strip().lower().rstrip(".")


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

database_name = parsed_database_url.path.lstrip("/").split("/", 1)[0]

if database_name != "invoice_agent_demo":
    raise RuntimeError("The public demo can connect only to invoice_agent_demo.")

database_hostname = normalize_hostname(parsed_database_url.hostname or "")

if not database_hostname:
    raise RuntimeError("The public demo requires a valid database hostname.")

if "@" not in DEMO_USER_EMAIL or "." not in DEMO_USER_EMAIL.rsplit("@", 1)[-1]:
    raise RuntimeError("DEMO_USER_EMAIL must be a valid email address.")

LOCAL_DEMO_ORIGIN = "http://127.0.0.1:18088"
is_local_demo = DEMO_FRONTEND_URL == LOCAL_DEMO_ORIGIN

if is_local_demo:
    if database_hostname != "host.docker.internal":
        raise RuntimeError(
            "The local demo origin requires the exact host.docker.internal database alias."
        )
else:
    allowed_database_hostname = normalize_hostname(
        required_env("DEMO_DATABASE_ALLOWED_HOST")
    )

    if (
        not allowed_database_hostname.endswith(".neon.tech")
        or database_hostname != allowed_database_hostname
    ):
        raise RuntimeError(
            "The demo database hostname must exactly match the approved Neon hostname."
        )

    try:
        parsed_frontend_url = urlparse(DEMO_FRONTEND_URL)
        frontend_hostname = normalize_hostname(
            parsed_frontend_url.hostname or ""
        )
        frontend_port = parsed_frontend_url.port
    except ValueError:
        raise RuntimeError("DEMO_FRONTEND_URL must be a valid HTTPS origin.") from None

    if (
        parsed_frontend_url.scheme != "https"
        or not frontend_hostname
        or parsed_frontend_url.username is not None
        or parsed_frontend_url.password is not None
        or parsed_frontend_url.path not in {"", "/"}
        or parsed_frontend_url.query
        or parsed_frontend_url.fragment
        or frontend_port not in {None, 443}
        or frontend_hostname == "localhost"
        or frontend_hostname.endswith((".localhost", ".local", ".internal"))
    ):
        raise RuntimeError(
            "DEMO_FRONTEND_URL must be a valid public HTTPS origin."
        )

    try:
        ipaddress.ip_address(frontend_hostname)
    except ValueError:
        pass
    else:
        raise RuntimeError(
            "DEMO_FRONTEND_URL must use an approved hostname, not an IP address."
        )

    allowed_frontend_hostname = normalize_hostname(
        required_env("DEMO_FRONTEND_ALLOWED_HOST")
    )

    if (
        not allowed_frontend_hostname
        or "/" in allowed_frontend_hostname
        or ":" in allowed_frontend_hostname
        or "@" in allowed_frontend_hostname
        or frontend_hostname != allowed_frontend_hostname
    ):
        raise RuntimeError(
            "The frontend hostname must exactly match DEMO_FRONTEND_ALLOWED_HOST."
        )

# Set the existing application's configuration before importing app modules.
os.environ["DATABASE_URL"] = DEMO_DATABASE_URL
os.environ["JWT_SECRET_KEY"] = DEMO_JWT_SECRET_KEY
os.environ["JWT_ACCESS_TOKEN_EXPIRE_MINUTES"] = "15"
os.environ["FRONTEND_URL"] = DEMO_FRONTEND_URL
os.environ["APP_ENV"] = "production"
os.environ["DEBUG"] = "false"
