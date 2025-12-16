"""Точка входа в приложение."""
import sys
import logging
import argparse
from pathlib import Path

import config
from runner import Runner


def setup_logging(debug: bool = False):
    """Настроить логирование."""
    level = logging.DEBUG if debug else getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    
    # Формат логов
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    # Консольный handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(logging.Formatter(log_format, date_format))
    
    # Файловый handler
    file_handler = logging.FileHandler(config.LOG_FILE, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(logging.Formatter(log_format, date_format))
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Отключить логирование токенов
    logging.getLogger("httpx").setLevel(logging.WARNING)


def validate_config():
    """Проверить наличие необходимых конфигурационных параметров."""
    errors = []
    
    if not config.SPOTIFY_CLIENT_ID:
        errors.append("SPOTIFY_CLIENT_ID не установлен")
    if not config.SPOTIFY_CLIENT_SECRET:
        errors.append("SPOTIFY_CLIENT_SECRET не установлен")
    if not config.SPOTIFY_REFRESH_TOKEN:
        errors.append("SPOTIFY_REFRESH_TOKEN не установлен (выполните авторизацию)")
    
    if not config.LZ_CLIENT_ID:
        errors.append("LZ_CLIENT_ID не установлен")
    if not config.LZ_CLIENT_SECRET:
        errors.append("LZ_CLIENT_SECRET не установлен")
    if not config.LZ_ACCESS_TOKEN and not config.LZ_REFRESH_TOKEN:
        errors.append("LZ_ACCESS_TOKEN или LZ_REFRESH_TOKEN не установлен (выполните авторизацию)")
    
    if errors:
        print("Ошибки конфигурации:")
        for error in errors:
            print(f"  - {error}")
        print("\nПроверьте файл .env и заполните все необходимые параметры.")
        return False
    
    return True


def main():
    """Главная функция."""
    parser = argparse.ArgumentParser(description="Spotify → Lolz.live интеграция")
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Включить режим отладки",
    )
    args = parser.parse_args()
    
    setup_logging(debug=args.debug)
    logger = logging.getLogger(__name__)
    
    if not validate_config():
        sys.exit(1)
    
    try:
        runner = Runner()
        runner.run()
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

