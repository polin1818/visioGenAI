import os
from datetime import timedelta
from dotenv import load_dotenv
from pathlib import Path

# On définit BASE_DIR (le dossier 'app')
BASE_DIR = Path(__file__).parent
# On force le chargement du .env qui est dans 'app'
load_dotenv(dotenv_path=BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SECRET_KEY = os.getenv("SECRET_KEY", "changemoi123456789")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR.parent}/visioGenAI.db")

# Répertoire pour les images/vidéos
MEDIA_DIR = BASE_DIR.parent / "media"
MEDIA_DIR.mkdir(exist_ok=True)