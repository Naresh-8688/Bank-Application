
import os
from pathlib import Path

from dotenv import load_dotenv

MAX_LOGIN_ATTEMPTS = 5

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

HOST = os.getenv("DB_HOST", "localhost")
PORT = int(os.getenv("DB_PORT", "3306"))
USER = os.getenv("DB_USER", "root")
PASSWORD = os.getenv("DB_PASSWORD", "")
DATABASE = os.getenv("DB_NAME", "flm_bms")

SENDERMAIL = os.getenv("SENDERMAIL", "")
MAILPASS = os.getenv("MAILPASS", "")

COM_DIR = Path(__file__).resolve().parents[1]
BANNERPATH = COM_DIR / "Banner.txt"
EXITBANNERPATH = COM_DIR / "exit_banner"

