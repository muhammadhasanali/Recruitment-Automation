"""All settings in one place. Values come from the .env file."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CV_DIR = DATA_DIR / "cvs"
CV_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "recruiter.db"

def _clean_key(v: str) -> str:
    # removes invisible characters (zero-width space etc.) that sneak in when copying keys
    return "".join(ch for ch in v if ch.isascii() and ch.isprintable()).strip()

ANTHROPIC_API_KEY = _clean_key(os.getenv("ANTHROPIC_API_KEY", ""))
GROQ_API_KEY = _clean_key(os.getenv("GROQ_API_KEY", ""))
GROQ_MODEL = os.getenv("GROQ_MODEL", "").strip()
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "").strip()
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "change-me").strip()
ASSESSMENT_THRESHOLD = int(os.getenv("ASSESSMENT_THRESHOLD", "80"))
REVIEW_THRESHOLD = int(os.getenv("REVIEW_THRESHOLD", "60"))
AUTO_SEND = os.getenv("AUTO_SEND", "false").strip().lower() == "true"
ASSESSMENT_LINK = os.getenv("ASSESSMENT_LINK", "").strip()
N8N_ASSESSMENT_WEBHOOK = os.getenv("N8N_ASSESSMENT_WEBHOOK", "").strip()

ALLOWED_EXT = {".pdf", ".docx", ".txt"}
MAX_FILE_MB = 10
