import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
load_dotenv(ROOT.parent / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
SUPABASE_KEY = (
    SUPABASE_SERVICE_ROLE_KEY
    or os.getenv("SUPABASE_KEY", "").strip()
    or os.getenv("SUPABASE_ANON_KEY", "").strip()
)

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "465").strip() or "465")
SMTP_EMAIL = os.getenv("SMTP_EMAIL", "devduttpadikkal1817@gmail.com").strip()
SMTP_SENDER_NAME = os.getenv("SMTP_SENDER_NAME", "AgriSense").strip()
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD", "").strip()

MODEL_PATH = ROOT / "models" / "yield_model.joblib"

# Map the column names of ANY source file to our standard names.
# When you get a real dataset, add its column names here (lowercase).
COLUMN_MAP = {
    "year": "year_label", "fiscal_year": "year_label", "crop_year": "year_label",
    "district": "district", "district_as_per_source": "district", "district_name": "district",
    "crop": "crop", "crop_name": "crop",
    "season": "season",
    "area": "area_ha", "area_ha": "area_ha",
    "production": "production_t", "production_t": "production_t",
}
REQUIRED = ["year_label", "district", "crop", "season", "area_ha", "production_t"]
