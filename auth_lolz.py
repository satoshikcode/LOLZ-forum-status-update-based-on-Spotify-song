"""Скрипт для авторизации в Lolz.live и получения токенов."""
import json
import sys
import webbrowser
from urllib.parse import urlencode, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
import httpx

import config


class CallbackHandler(BaseHTTPRequestHandler):
    """Обработчик OAuth callback для Implicit Grant flow."""
    
    def do_GET(self):
        """Обработать GET запрос с токеном в hash фрагменте."""
        if self.path.startswith("/callback_token"):
            # Обработка запроса с токеном от JavaScript
            query = parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            access_token = query.get("access_token", [None])[0]
            expires_in = query.get("expires_in", [None])[0]
            self.server.callback_token = access_token
            self.server.callback_expires_in = expires_in
            self.send_response(200)
            self.send_header("Content-type", "text/plain")
            self.end_headers()
            self.wfile.write(b"OK")
        elif self.path.startswith("/callback_error"):
            # Обработка запроса с ошибкой от JavaScript
            query = parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            error = query.get("error", [None])[0]
            error_description = query.get("error_description", [None])[0]
            self.server.callback_error = error
            self.server.callback_error_description = error_description
            self.send_response(200)
            self.send_header("Content-type", "text/plain")
            self.end_headers()
            self.wfile.write(b"OK")
        elif self.path.startswith("/callback"):
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Авторизация</title>
                <meta charset="utf-8">
            </head>
            <body>
                <h1>Обработка авторизации...</h1>
                <script>
                    const hash = window.location.hash.substring(1);
                    const params = new URLSearchParams(hash);
                    const access_token = params.get('access_token');
                    const error = params.get('error');
                    const error_description = params.get('error_description');
                    
                    if (error) {
                        document.body.innerHTML = '<h1>Ошибка авторизации</h1><p>' + error + '</p><p>' + (error_description || '') + '</p>';
                        fetch('/callback_error?' + new URLSearchParams({error: error, error_description: error_description || ''}));
                    } else if (access_token) {
                        document.body.innerHTML = '<h1>Успешно!</h1><p>Вы можете закрыть это окно.</p>';
                        fetch('/callback_token?' + new URLSearchParams({access_token: access_token, expires_in: params.get('expires_in') || ''}));
                    } else {
                        document.body.innerHTML = '<h1>Ошибка</h1><p>Токен не найден в URL</p>';
                    }
                </script>
            </body>
            </html>
            """
            self.wfile.write(html.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        """Отключить логирование HTTP сервера."""
        pass


def get_tokens():
    """Получить токены через OAuth2 Implicit Grant flow (response_type=token)."""
    print("=" * 60)
    print("Авторизация в Lolz.live (Implicit Grant)")
    print("=" * 60)
    
    if not config.LZ_CLIENT_ID:
        print("Ошибка: LZ_CLIENT_ID должен быть установлен в .env")
        return None
    
    auth_params = {
        "client_id": config.LZ_CLIENT_ID,
        "response_type": "token",
        "redirect_uri": config.LZ_REDIRECT_URI,
        "scope": config.LZ_SCOPES,
    }
    
    auth_url = f"{config.LZ_AUTH_BASE}/oauth/authorize?" + urlencode(auth_params)
    
    print(f"\nПараметры авторизации:")
    print(f"  Client ID: {config.LZ_CLIENT_ID}")
    print(f"  Redirect URI: {config.LZ_REDIRECT_URI}")
    print(f"  Scopes: {config.LZ_SCOPES}")
    print(f"  Response Type: token (Implicit Grant)")
    print(f"\nОткройте этот URL в браузере:")
    print(auth_url)
    print("\nПосле авторизации токен будет в URL (после #).")
    
    # Запускаем локальный сервер для получения callback
    bind_host = "127.0.0.1"
    port = 8888
    server = None
    for attempt_port in range(8888, 8898):
        try:
            server = HTTPServer((bind_host, attempt_port), CallbackHandler)
            if attempt_port != 8888:
                print(f"Порт 8888 занят, используем порт {attempt_port}")
            break
        except OSError:
            continue
    
    if not server:
        print("Ошибка: не удалось найти свободный порт")
        return None
    
    server.callback_token = None
    server.callback_expires_in = None
    server.callback_error = None
    server.callback_error_description = None
    
    try:
        webbrowser.open(auth_url)
        print("\nОжидание авторизации...")
        print("После авторизации страница автоматически закроется.")
        
        import time
        max_wait = 300  # 5 минут
        start_time = time.time()
        request_count = 0
        while time.time() - start_time < max_wait:
            server.timeout = 1
            try:
                server.handle_request()
                request_count += 1
            except:
                pass
            if server.callback_token or server.callback_error:
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nПрервано пользователем")
        return None
    finally:
        server.server_close()
    
    if server.callback_error:
        print(f"\nОшибка: {server.callback_error}")
        if server.callback_error_description:
            print(f"Описание: {server.callback_error_description}")
        return None
    
    if not server.callback_token:
        print("\nТокен не получен. Убедитесь, что вы авторизовались и токен в URL.")
        return None
    
    access_token = server.callback_token
    expires_in = server.callback_expires_in
    
    print(f"\n✓ Токен получен!")
    if expires_in:
        print(f"  Срок действия: {expires_in} секунд")
    print(f"\nДобавьте в .env:")
    print(f"LZ_ACCESS_TOKEN={access_token}")
    
    user_id = None
    try:
        user_response = httpx.get(
            f"{config.LZ_API_BASE}/users/me",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10.0,
        )
        if user_response.status_code == 200:
            user_data = user_response.json()
            user_id = user_data.get("user_id")
            if user_id:
                print(f"LZ_USER_ID={user_id}")
    except Exception as e:
        print(f"Предупреждение: не удалось получить user_id: {e}")
    
    tokens_data = {}
    if config.TOKENS_FILE.exists():
        with open(config.TOKENS_FILE, "r", encoding="utf-8") as f:
            tokens_data = json.load(f)
    
    tokens_data["lolz_access_token"] = access_token
    if user_id:
        tokens_data["lolz_user_id"] = str(user_id)
    if expires_in:
        import time
        tokens_data["lolz_token_expires_at"] = int(time.time()) + int(expires_in)
    
    with open(config.TOKENS_FILE, "w", encoding="utf-8") as f:
        json.dump(tokens_data, f, indent=2)
    
    print(f"\nТокены также сохранены в {config.TOKENS_FILE}")
    return access_token


if __name__ == "__main__":
    get_tokens()
