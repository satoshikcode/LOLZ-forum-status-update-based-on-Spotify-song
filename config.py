"""Конфигурация приложения."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Корневая директория проекта
BASE_DIR = Path(__file__).parent

# Spotify OAuth2
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET", "")
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")
SPOTIFY_SCOPES = os.getenv("SPOTIFY_SCOPES", "user-read-currently-playing user-read-playback-state")
SPOTIFY_REFRESH_TOKEN = os.getenv("SPOTIFY_REFRESH_TOKEN", "")

# Lolz.live OAuth2
LZ_CLIENT_ID = os.getenv("LZ_CLIENT_ID", "")
LZ_CLIENT_SECRET = os.getenv("LZ_CLIENT_SECRET", "")
LZ_REDIRECT_URI = os.getenv("LZ_REDIRECT_URI", "http://127.0.0.1:8888/callback")
LZ_SCOPES = os.getenv("LZ_SCOPES", "post basic read")
LZ_ACCESS_TOKEN = os.getenv("LZ_ACCESS_TOKEN", "")
LZ_REFRESH_TOKEN = os.getenv("LZ_REFRESH_TOKEN", "")
LZ_USER_ID = os.getenv("LZ_USER_ID", "")
LZ_API_BASE = "https://prod-api.lolz.live"
LZ_AUTH_BASE = "https://lolz.live"

POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "15"))
MIN_UPDATE_INTERVAL = int(os.getenv("MIN_UPDATE_INTERVAL", "20"))
STATUS_TEMPLATE = os.getenv("STATUS_TEMPLATE", "{artist} — {track}")
ABOUT_TEMPLATE = os.getenv("ABOUT_TEMPLATE", "Now playing: {track} — {artist} | {url}")
SIGNATURE_TEMPLATE = os.getenv("SIGNATURE_TEMPLATE", "Spotify: {url}")
ENABLE_LIKE = os.getenv("ENABLE_LIKE", "false").lower() == "true"
ENABLE_ADD_TO_PLAYLIST = os.getenv("ENABLE_ADD_TO_PLAYLIST", "false").lower() == "true"
PLAYLIST_ID = os.getenv("PLAYLIST_ID", "")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "spotify_lolz.log")

TOKENS_FILE = BASE_DIR / "tokens.json"
STATE_FILE = BASE_DIR / "state.json"

