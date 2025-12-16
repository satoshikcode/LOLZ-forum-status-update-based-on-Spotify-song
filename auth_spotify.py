"""Скрипт для авторизации в Spotify и получения refresh token."""
import json
import sys
import webbrowser
from urllib.parse import urlencode, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
import httpx

import config


class CallbackHandler(BaseHTTPRequestHandler):
    """Обработчик OAuth callback."""
    
    def do_GET(self):
        """Обработать GET запрос с кодом авторизации."""
        if self.path.startswith("/callback"):
            query = parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            code = query.get("code", [None])[0]
            error = query.get("error", [None])[0]
            
            if error:
                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    f"<html><body><h1>Ошибка авторизации</h1><p>{error}</p></body></html>".encode("utf-8")
                )
                self.server.callback_code = None
                self.server.callback_error = error
            elif code:
                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    "<html><body><h1>Успешно!</h1><p>Вы можете закрыть это окно.</p></body></html>".encode("utf-8")
                )
                self.server.callback_code = code
            else:
                self.send_response(400)
                self.end_headers()
                self.server.callback_code = None
    
    def log_message(self, format, *args):
        """Отключить логирование HTTP сервера."""
        pass


def get_refresh_token():
    """Получить refresh token через OAuth2 Authorization Code flow."""
    print("=" * 60)
    print("Авторизация в Spotify")
    print("=" * 60)
    
    if not config.SPOTIFY_CLIENT_ID or not config.SPOTIFY_CLIENT_SECRET:
        print("Ошибка: SPOTIFY_CLIENT_ID и SPOTIFY_CLIENT_SECRET должны быть установлены в .env")
        return None
    
    auth_params = {
        "client_id": config.SPOTIFY_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": config.SPOTIFY_REDIRECT_URI,
        "scope": config.SPOTIFY_SCOPES,
    }
    
    auth_url = "https://accounts.spotify.com/authorize?" + urlencode(auth_params)
    
    print(f"\nОткройте этот URL в браузере:")
    print(auth_url)
    print("\nПосле авторизации вы будете перенаправлены обратно.")
    
    port = 8888
    server = None
    for attempt_port in range(8888, 8898):
        try:
            server = HTTPServer(("127.0.0.1", attempt_port), CallbackHandler)
            if attempt_port != 8888:
                print(f"Порт 8888 занят, используем порт {attempt_port}")
            break
        except OSError:
            continue
    
    if not server:
        print("Ошибка: не удалось найти свободный порт")
        return None
    
    server.callback_code = None
    server.callback_error = None
    
    try:
        webbrowser.open(auth_url)
        print("\nОжидание авторизации...")
        server.timeout = 300  # 5 минут таймаут
        server.handle_request()
    except KeyboardInterrupt:
        print("\nПрервано пользователем")
        return None
    finally:
        server.server_close()
    
    if server.callback_error:
        print(f"\nОшибка: {server.callback_error}")
        return None
    
    if not server.callback_code:
        print("\nКод авторизации не получен")
        return None
    
    print("\nПолучение токенов...")
    try:
        response = httpx.post(
            "https://accounts.spotify.com/api/token",
            data={
                "grant_type": "authorization_code",
                "code": server.callback_code,
                "redirect_uri": config.SPOTIFY_REDIRECT_URI,
                "client_id": config.SPOTIFY_CLIENT_ID,
                "client_secret": config.SPOTIFY_CLIENT_SECRET,
            },
            timeout=10.0,
        )
        response.raise_for_status()
        data = response.json()
        
        refresh_token = data.get("refresh_token")
        access_token = data.get("access_token")
        
        if refresh_token:
            print(f"\n✓ Refresh token получен!")
            print(f"\nДобавьте в .env:")
            print(f"SPOTIFY_REFRESH_TOKEN={refresh_token}")
            
            tokens_data = {}
            if config.TOKENS_FILE.exists():
                with open(config.TOKENS_FILE, "r", encoding="utf-8") as f:
                    tokens_data = json.load(f)
            
            tokens_data["spotify_access_token"] = access_token
            tokens_data["spotify_refresh_token"] = refresh_token
            
            with open(config.TOKENS_FILE, "w", encoding="utf-8") as f:
                json.dump(tokens_data, f, indent=2)
            
            print(f"\nТокены также сохранены в {config.TOKENS_FILE}")
            return refresh_token
        else:
            print("\nОшибка: refresh_token не найден в ответе")
            return None
            
    except Exception as e:
        print(f"\nОшибка при получении токенов: {e}")
        return None


if __name__ == "__main__":
    get_refresh_token()

