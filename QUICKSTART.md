# Быстрый старт

## 1. Установка зависимостей

pip install -r requirements.txt

## 2. Настройка OAuth приложений

### Spotify

1. Перейдите на https://developer.spotify.com/dashboard
2. Создайте новое приложение
3. Добавьте Redirect URI: `http://127.0.0.1:8888/callback`
4. Скопируйте Client ID и Client Secret

### Lolz.live

1. Перейдите в настройки форума (создания приложения https://lolz.live/account/api)
2. Создайте новое приложение
3. Redirect URI не меняйте
4. При получению укажите scopes: `post basic read`
5. Скопируйте Client ID и Client Secret приложения

## 3. Настройка конфигурации

1. Создайте файл `.env` в корне проекта УБЕРИТЕ .txt
2. Заполните необходимые параметры:

```env
SPOTIFY_CLIENT_ID=ваш_spotify_client_id
SPOTIFY_CLIENT_SECRET=ваш_spotify_client_secret
LZ_CLIENT_ID=ваш_lolz_client_id
LZ_CLIENT_SECRET=ваш_lolz_client_secret
LZ_ACCESS_TOKEN=апи_ключ_приложения
LZ_USER_ID=возьмите_с_постоянной_ссылки_на_профиль
```

## 4. Получение токенов

### Spotify

```bash
python auth_spotify.py
```

Скрипт откроет браузер для авторизации. После успешной авторизации `refresh_token` будет сохранен автоматически в `tokens.json`.

### Lolz.live

```bash
python auth_lolz.py
```


Скрипт откроет браузер для авторизации. После успешной авторизации токены и `user_id` будут сохранены автоматически в `tokens.json`.

**Важно:** Используется Implicit Grant flow (`response_type=token`), токен приходит напрямую в URL.

## 5. Настройка шаблонов (опционально)

В файле `.env` можно настроить шаблоны:

```env
STATUS_TEMPLATE={artist} — {track}
```

**Ограничения:**
- Статус (`user_title`): максимум 64 символа, без эмодзи
- Остальные поля: без ограничений (в разумных пределах)

## 6. Запуск

```bash
python main.py
```

Для отладки:
```bash
python main.py --debug
```

## Проверка работы

1. Убедитесь, что Spotify воспроизводит музыку
2. Запустите скрипт
3. Смените трек в Spotify
4. Проверьте профиль на lolz.live - статус должен обновиться в течение 15-30 секунд

## Решение проблем

### Ошибка "Access token отсутствует"

- Выполните авторизацию через `auth_spotify.py` и `auth_lolz.py`
- Проверьте, что токены сохранены в `tokens.json`

### Ошибка "Rate limit достигнут"

- Скрипт автоматически обрабатывает rate limits
- Убедитесь, что не запущено несколько экземпляров одновременно

### Профиль не обновляется

- Проверьте логи в `spotify_lolz.log`
- Убедитесь, что у токена Lolz есть scope `post`
- Запустите с флагом `--debug` для подробных логов

### Статус не меняется

- Убедитесь, что используется поле `user_title` (не `status`)
- Проверьте, что статус не превышает 64 символа
- Убедитесь, что в статусе нет эмодзи
