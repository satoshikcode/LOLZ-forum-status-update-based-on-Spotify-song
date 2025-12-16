"""Клиент для работы с Lolz.live Forum API."""
import json
import time
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path
import httpx

import config

logger = logging.getLogger(__name__)


class LolzClient:
    """Клиент для взаимодействия с Lolz.live API."""
    
    def __init__(self):
        self.client_id = config.LZ_CLIENT_ID
        self.client_secret = config.LZ_CLIENT_SECRET
        self.redirect_uri = config.LZ_REDIRECT_URI
        self.scopes = config.LZ_SCOPES
        self.api_base = config.LZ_API_BASE
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.token_expires_at: float = 0
        self.user_id: Optional[str] = None
        self.user_fields_cache: Optional[Dict[str, Any]] = None
        self._load_tokens()
    
    def _load_tokens(self):
        """Загрузить токены из файла."""
        if config.TOKENS_FILE.exists():
            try:
                with open(config.TOKENS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.access_token = data.get("lolz_access_token") or config.LZ_ACCESS_TOKEN
                    self.refresh_token = data.get("lolz_refresh_token") or config.LZ_REFRESH_TOKEN
                    self.token_expires_at = data.get("lolz_token_expires_at", 0)
                    self.user_id = data.get("lolz_user_id") or config.LZ_USER_ID
                    
                    if self.access_token and not self.token_expires_at:
                        self.token_expires_at = 1923604571
            except Exception as e:
                logger.warning(f"Не удалось загрузить токены: {e}")
        
        if not self.access_token:
            self.access_token = config.LZ_ACCESS_TOKEN
        if not self.refresh_token:
            self.refresh_token = config.LZ_REFRESH_TOKEN
        if not self.user_id:
            self.user_id = config.LZ_USER_ID
        
        if self.access_token and not self.token_expires_at:
            self.token_expires_at = 1923604571
    
    def _save_tokens(self):
        """Сохранить токены в файл."""
        try:
            data = {}
            if config.TOKENS_FILE.exists():
                with open(config.TOKENS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
            
            data["lolz_access_token"] = self.access_token
            data["lolz_refresh_token"] = self.refresh_token
            data["lolz_token_expires_at"] = self.token_expires_at
            data["lolz_user_id"] = self.user_id
            
            with open(config.TOKENS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Не удалось сохранить токены: {e}")
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Получить заголовки для авторизации."""
        if not self.access_token:
            raise ValueError("Access token отсутствует. Выполните авторизацию.")
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
    
    def _refresh_access_token(self) -> bool:
        """Обновить access token используя refresh token или client credentials."""
        if not self.client_id or not self.client_secret:
            logger.error("Client ID или Client Secret отсутствуют")
            return False
        
        if self.refresh_token:
            try:
                auth_base = config.LZ_AUTH_BASE if hasattr(config, 'LZ_AUTH_BASE') else "https://lolz.live"
                response = httpx.post(
                    f"{auth_base}/oauth/token",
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
                if "refresh_token" in data:
                    self.refresh_token = data["refresh_token"]
                
                expires_in = data.get("expires_in", 3600)
                self.token_expires_at = time.time() + expires_in - 60
                
                self._save_tokens()
                logger.info("Lolz access token обновлен через refresh token")
                return True
            except Exception as e:
                logger.warning(f"Ошибка обновления через refresh token: {e}, пробую client credentials")
        
        try:
            auth_base = config.LZ_AUTH_BASE if hasattr(config, 'LZ_AUTH_BASE') else "https://lolz.live"
            response = httpx.post(
                f"{auth_base}/oauth/token",
                json={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "scope": self.scopes,
                },
                headers={"Content-Type": "application/json"},
                timeout=10.0,
            )
            
            if response.status_code != 200:
                logger.error(f"Ошибка получения токена через client credentials: {response.status_code}")
                try:
                    error_data = response.json()
                    logger.error(f"Ответ сервера: {error_data}")
                except:
                    logger.error(f"Текст ответа: {response.text}")
                return False
            
            response.raise_for_status()
            data = response.json()
            
            self.access_token = data["access_token"]
            expire_date = data.get("expire_date")
            if expire_date:
                self.token_expires_at = expire_date
            else:
                self.token_expires_at = time.time() + 3600
            
            self._save_tokens()
            logger.info("Lolz access token получен через client credentials")
            return True
        except Exception as e:
            logger.error(f"Ошибка обновления Lolz token: {e}")
            if hasattr(e, "response") and e.response is not None:
                try:
                    error_data = e.response.json()
                    logger.error(f"Детали ошибки: {error_data}")
                except:
                    logger.error(f"Текст ошибки: {e.response.text}")
            return False
    
    def _ensure_valid_token(self):
        """Убедиться, что токен валиден."""
        if not self.access_token:
            if not self._refresh_access_token():
                raise ValueError("Не удалось обновить токен Lolz")
            return
        
        current_time = time.time()
        if not self.token_expires_at or self.token_expires_at == 0:
            return
        if self.token_expires_at > current_time:
            return
        logger.info("Токен истек, обновляю...")
        if not self._refresh_access_token():
            raise ValueError("Не удалось обновить токен Lolz")
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[httpx.Response]:
        """Выполнить запрос с обработкой ошибок и rate limiting."""
        self._ensure_valid_token()
        
        if not endpoint.startswith("/"):
            endpoint = "/" + endpoint
        url = f"{self.api_base}{endpoint}"
        headers = self._get_auth_headers()
        headers.update(kwargs.pop("headers", {}))
        
        max_retries = 3
        retry_delay = 0.2
        
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    time.sleep(retry_delay * (2 ** attempt))
                else:
                    time.sleep(retry_delay)
                
                response = httpx.request(
                    method,
                    url,
                    headers=headers,
                    timeout=10.0,
                    **kwargs,
                )
                
                if response.status_code == 401:
                    logger.warning("Lolz token истек, обновляю...")
                    if self._refresh_access_token():
                        headers = self._get_auth_headers()
                        headers.update(kwargs.pop("headers", {}))
                        continue
                    else:
                        return None
                
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", "60"))
                    logger.warning(f"Rate limit достигнут, жду {retry_after} секунд")
                    time.sleep(retry_after)
                    continue
                
                response.raise_for_status()
                return response
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code in [429, 500, 502, 503, 504]:
                    if attempt < max_retries - 1:
                        continue
                logger.error(f"HTTP ошибка {e.response.status_code}: {e}")
                return None
            except Exception as e:
                logger.error(f"Ошибка запроса к Lolz API: {e}")
                return None
        
        return None
    
    def get_user(self, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Получить информацию о пользователе."""
        if not user_id:
            user_id = self.user_id or "me"
        
        response = self._make_request("GET", f"/users/{user_id}")
        if response:
            return response.json()
        return None
    
    def get_user_fields(self) -> Optional[Dict[str, Any]]:
        """Получить список редактируемых полей пользователя."""
        if self.user_fields_cache:
            return self.user_fields_cache
        
        if not self.user_id:
            # Получаем user_id из текущего пользователя
            user = self.get_user("me")
            if user:
                self.user_id = str(user.get("user_id", ""))
                self._save_tokens()
        
        if not self.user_id:
            logger.error("Не удалось определить user_id")
            return None
        
        user = self.get_user(self.user_id)
        if user:
            self.user_fields_cache = user
            logger.debug(f"Поля пользователя из API: {list(user.keys())}")
            return user
        
        return None
    
    def edit_user(self, fields: Dict[str, Any]) -> bool:
        """Редактировать профиль пользователя."""
        if not self.user_id:
            user = self.get_user("me")
            if user:
                self.user_id = str(user.get("user_id", ""))
                self._save_tokens()
        
        if not self.user_id:
            logger.error("Не удалось определить user_id для редактирования")
            return False
        
        logger.info(f"Обновление профиля пользователя {self.user_id}")
        logger.info(f"Отправляемые поля: {list(fields.keys())}")
        for key, value in fields.items():
            logger.info(f"  {key}: {value[:50]}..." if len(str(value)) > 50 else f"  {key}: {value}")
        
        response = self._make_request(
            "PUT",
            f"/users/{self.user_id}",
            json=fields,
        )
        
        if response:
            content_type = response.headers.get("content-type", "").lower()
            if "application/json" in content_type:
                try:
                    response_data = response.json()
                    logger.info(f"Профиль обновлен: {list(fields.keys())}")
                    logger.debug(f"Ответ API: {response_data}")
                    return True
                except Exception as e:
                    logger.warning(f"Ошибка парсинга JSON ответа: {e}")
                    if response.status_code == 200:
                        logger.info(f"Профиль обновлен (статус 200): {list(fields.keys())}")
                        return True
            elif response.status_code == 200:
                logger.info(f"Профиль обновлен (статус 200): {list(fields.keys())}")
                return True
        
        logger.error("Не получен ответ от API при обновлении профиля")
        return False

