import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Telegram Settings
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_ADMIN_IDS_STR = os.getenv("ALLOWED_ADMIN_IDS", "")
ALLOWED_ADMIN_IDS = []
if ALLOWED_ADMIN_IDS_STR:
    ALLOWED_ADMIN_IDS = [int(x.strip()) for x in ALLOWED_ADMIN_IDS_STR.split(",") if x.strip().isdigit()]

# Gemini API Settings
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Instagram Settings
INSTAGRAM_USERNAME = os.getenv("INSTAGRAM_USERNAME")
INSTAGRAM_PASSWORD = os.getenv("INSTAGRAM_PASSWORD")
INSTAGRAM_PROXY = os.getenv("INSTAGRAM_PROXY") or None

# Directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_DIR = os.path.join(BASE_DIR, "temp")
DB_PATH = os.path.join(BASE_DIR, "agent_database.db")

# Create temp directory if not exists
os.makedirs(TEMP_DIR, exist_ok=True)

def validate_config():
    errors = []
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        errors.append("TELEGRAM_BOT_TOKEN is missing or not configured in .env")
    if not ALLOWED_ADMIN_IDS:
        errors.append("ALLOWED_ADMIN_IDS is missing or invalid in .env")
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        errors.append("GEMINI_API_KEY is missing or not configured in .env")
    if not INSTAGRAM_USERNAME or INSTAGRAM_USERNAME == "YOUR_INSTAGRAM_USERNAME_HERE":
        errors.append("INSTAGRAM_USERNAME is missing or not configured in .env")
    if not INSTAGRAM_PASSWORD or INSTAGRAM_PASSWORD == "YOUR_INSTAGRAM_PASSWORD_HERE":
        errors.append("INSTAGRAM_PASSWORD is missing or not configured in .env")
    
    if errors:
        print("\n--- Configuration Errors ---")
        for err in errors:
            print(f"- {err}")
        print("----------------------------\n")
        return False
    return True
