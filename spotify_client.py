"""Клиент для работы с Spotify Web API."""
import json
import time
import logging
from typing import Optional, Dict, Any
from pathlib import Path
import httpx

import config

logger = logging.getLogger(__name__)

SPOTIFY_API_BASE = "https://api.spotify.com/v1"
SPOTIFY_TOKEN_URL = "https://accounts.spotify.com/api/token"


class SpotifyClient:
    """Клиент для взаимодействия с Spotify API."""
    
    def __init__(self):
        self.client_id = config.SPOTIFY_CLIENT_ID
        self.client_secret = config.SPOTIFY_CLIENT_SECRET
        self.redirect_uri = config.SPOTIFY_REDIRECT_URI
        self.scopes = config.SPOTIFY_SCOPES
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.token_expires_at: float = 0
        self._load_tokens()
    
    def _load_tokens(self):
        """Загрузить токены из файла."""
        if config.TOKENS_FILE.exists():
            try:
                with open(config.TOKENS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.access_token = data.get("spotify_access_token")
                    self.refresh_token = data.get("spotify_refresh_token") or config.SPOTIFY_REFRESH_TOKEN
                    self.token_expires_at = data.get("spotify_token_expires_at", 0)
            except Exception as e:
                logger.warning(f"Не удалось загрузить токены: {e}")
        
        if not self.refresh_token:
            self.refresh_token = config.SPOTIFY_REFRESH_TOKEN
    
    def _save_tokens(self):
        """Сохранить токены в файл."""
        try:
            data = {}
            if config.TOKENS_FILE.exists():
                with open(config.TOKENS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
            
            data["spotify_access_token"] = self.access_token
            data["spotify_refresh_token"] = self.refresh_token
            data["spotify_token_expires_at"] = self.token_expires_at
            
            with open(config.TOKENS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Не удалось сохранить токены: {e}")
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Получить заголовки для авторизации."""
        if not self.access_token:
            raise ValueError("Access token отсутствует. Выполните авторизацию.")
        return {"Authorization": f"Bearer {self.access_token}"}
    
    def _refresh_access_token(self) -> bool:
        """Обновить access token используя refresh token."""
        if not self.refresh_token:
            logger.error("Refresh token отсутствует. Требуется повторная авторизация.")
            return False
        
        try:
            response = httpx.post(
                "https://accounts.spotify.com/api/token",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                },
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()
            
            self.access_token = data["access_token"]
            expires_in = data.get("expires_in", 3600)
            self.token_expires_at = time.time() + expires_in - 60
            
            if "refresh_token" in data:
                self.refresh_token = data["refresh_token"]
            
            self._save_tokens()
            logger.info("Spotify access token обновлен")
            return True
        except Exception as e:
            logger.error(f"Ошибка обновления Spotify token: {e}")
            return False
    
    def _ensure_valid_token(self):
        """Убедиться, что токен валиден."""
        if not self.access_token or time.time() >= self.token_expires_at:
            if not self._refresh_access_token():
                raise ValueError("Не удалось обновить токен Spotify")
    
    def get_current_track(self) -> Optional[Dict[str, Any]]:
        self._ensure_valid_token()
        
        try:
            response = httpx.get(
                f"{SPOTIFY_API_BASE}/me/player/currently-playing",
                headers=self._get_auth_headers(),
                timeout=10.0,
            )
            
            if response.status_code == 204:
                return None
            
            response.raise_for_status()
            data = response.json()
            
            if not data.get("is_playing", False):
                return None
            
            item = data.get("item")
            if not item:
                return None
            
            track_id = item["id"]
            track_name = item["name"]
            artists = [artist["name"] for artist in item.get("artists", [])]
            artists_str = ", ".join(artists)
            
            album = item.get("album", {})
            album_name = album.get("name", "")
            images = album.get("images", [])
            album_cover_url = images[0]["url"] if images else ""
            
            track_url = item.get("external_urls", {}).get("spotify", "")
            
            return {
                "track_id": track_id,
                "track_name": track_name,
                "artists": artists_str,
                "album_name": album_name,
                "album_cover_url": album_cover_url,
                "track_url": track_url,
                "is_playing": data.get("is_playing", False),
                "progress_ms": data.get("progress_ms", 0),
                "duration_ms": item.get("duration_ms", 0),
            }
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                logger.warning("Spotify token истек, обновляю...")
                if self._refresh_access_token():
                    return self.get_current_track()
            logger.error(f"HTTP ошибка при получении трека: {e}")
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении текущего трека: {e}")
            return None
    
    def like_track(self, track_id: str) -> bool:
        """Лайкнуть трек."""
        self._ensure_valid_token()
        
        try:
            response = httpx.put(
                f"{SPOTIFY_API_BASE}/me/tracks",
                headers={**self._get_auth_headers(), "Content-Type": "application/json"},
                json={"ids": [track_id]},
                timeout=10.0,
            )
            response.raise_for_status()
            logger.info(f"Трек {track_id} добавлен в избранное")
            return True
        except Exception as e:
            logger.error(f"Ошибка при лайке трека: {e}")
            return False
    
    def add_to_playlist(self, track_id: str, playlist_id: str) -> bool:
        """Добавить трек в плейлист."""
        self._ensure_valid_token()
        
        try:
            response = httpx.post(
                f"{SPOTIFY_API_BASE}/playlists/{playlist_id}/tracks",
                headers={**self._get_auth_headers(), "Content-Type": "application/json"},
                json={"uris": [f"spotify:track:{track_id}"]},
                timeout=10.0,
            )
            response.raise_for_status()
            logger.info(f"Трек {track_id} добавлен в плейлист {playlist_id}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при добавлении в плейлист: {e}")
            return False

