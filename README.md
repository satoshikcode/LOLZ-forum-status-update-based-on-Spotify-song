# Spotify → Lolz.live Integration

Автоматическое обновление профиля на lolz.live при смене трека в Spotify.

## Возможности

- Автоматический мониторинг текущего трека в Spotify
- Обновление статуса профиля на lolz.live
- Настраиваемые шаблоны для полей профиля
- Rate limiting и обработка ошибок
- Безопасное хранение токенов

## Требования

- Python 3.8+
- Аккаунт Spotify Premium (желательно)
- OAuth приложения для Spotify и Lolz.live

## Установка

1. Установите зависимости:
```bash
pip install -r requirements.txt
```

2. Создайте файл `.env` и заполните:
```env
SPOTIFY_CLIENT_ID=ваш_spotify_client_id
SPOTIFY_CLIENT_SECRET=ваш_spotify_client_secret
LZ_CLIENT_ID=ваш_lolz_client_id
LZ_CLIENT_SECRET=ваш_lolz_client_secret
LZ_ACCESS_TOKEN=апи_ключ_приложения
LZ_USER_ID=возьмите_с_постоянной_ссылки_на_профиль
```

3. Получите токены авторизации (см. [QUICKSTART.md](QUICKSTART.md))

## Быстрый старт

Подробные инструкции см. в [QUICKSTART.md](QUICKSTART.md)

## Использование

```bash
python main.py
```

Для отладки:
```bash
python main.py --debug
```

## Конфигурация

Настройки в файле `.env`:

- `POLL_INTERVAL` - интервал опроса Spotify (секунды, по умолчанию 15)
- `MIN_UPDATE_INTERVAL` - минимальный интервал между обновлениями (секунды, по умолчанию 20)
- `STATUS_TEMPLATE` - шаблон для статуса (по умолчанию `{artist} — {track}`)

Доступные переменные в шаблонах:
- `{track}` - название трека
- `{artist}` - исполнитель(и)
- `{album}` - название альбома
- `{url}` - ссылка на трек в Spotify
- `{cover}` - URL обложки альбома

## Безопасность

- Токены хранятся локально в `tokens.json`
- Токены не логируются
- Используется OAuth2 для авторизации
