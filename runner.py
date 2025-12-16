"""Основной цикл polling и обработка событий."""
import time
import logging
from typing import Optional

from spotify_client import SpotifyClient
from lolz_client import LolzClient
from formatter import Formatter
from state_store import StateStore
import config

logger = logging.getLogger(__name__)


class Runner:
    """Основной класс для запуска мониторинга и обновления."""
    
    def __init__(self):
        self.spotify = SpotifyClient()
        self.lolz = LolzClient()
        self.state = StateStore()
        self.formatter: Optional[Formatter] = None
        self._init_formatter()
    
    def _init_formatter(self):
        try:
            user_fields = self.lolz.get_user_fields()
            self.formatter = Formatter(user_fields)
            logger.info("Форматтер инициализирован")
        except Exception as e:
            logger.warning(f"Не удалось получить поля пользователя, используем дефолты: {e}")
            self.formatter = Formatter()
    
    def _handle_track_change(self, track_data: dict):
        track_id = track_data.get("track_id")
        
        if not self.state.is_new_track(track_id):
            logger.debug(f"Трек не изменился: {track_id}")
            return
        
        if not self.state.can_update():
            logger.debug("Слишком рано для обновления (MIN_UPDATE_INTERVAL)")
            return
        
        logger.info(f"Новый трек: {track_data.get('track_name')} — {track_data.get('artists')}")
        
        if config.ENABLE_LIKE:
            self.spotify.like_track(track_id)
        if config.ENABLE_ADD_TO_PLAYLIST and config.PLAYLIST_ID:
            self.spotify.add_to_playlist(track_id, config.PLAYLIST_ID)
        fields = self.formatter.prepare_profile_update(
            track_data,
            status_template=config.STATUS_TEMPLATE,
            about_template=config.ABOUT_TEMPLATE if config.ABOUT_TEMPLATE else None,
            signature_template=config.SIGNATURE_TEMPLATE if config.SIGNATURE_TEMPLATE else None,
        )
        
        if not fields:
            logger.warning("Нет полей для обновления")
            return
        
        if self.lolz.edit_user(fields):
            self.state.mark_track_played(track_id)
            self.state.mark_updated()
            logger.info("Профиль успешно обновлен")
        else:
            logger.error("Не удалось обновить профиль")
    
    def _handle_no_track(self):
        logger.debug("Ничего не играет")
    
    def run_once(self):
        """Выполнить одну итерацию проверки."""
        try:
            track_data = self.spotify.get_current_track()
            
            if track_data:
                self._handle_track_change(track_data)
            else:
                self._handle_no_track()
                
        except Exception as e:
            logger.error(f"Ошибка в итерации: {e}", exc_info=True)
    
    def run(self):
        """Запустить основной цикл polling."""
        logger.info("Запуск мониторинга Spotify → Lolz.live")
        logger.info(f"Интервал опроса: {config.POLL_INTERVAL} секунд")
        logger.info(f"Минимальный интервал обновления: {config.MIN_UPDATE_INTERVAL} секунд")
        
        try:
            while True:
                self.run_once()
                time.sleep(config.POLL_INTERVAL)
        except KeyboardInterrupt:
            logger.info("Остановка по запросу пользователя")
        except Exception as e:
            logger.error(f"Критическая ошибка: {e}", exc_info=True)
            raise

