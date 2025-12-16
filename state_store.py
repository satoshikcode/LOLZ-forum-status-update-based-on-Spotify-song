"""Хранение состояния для дедупликации."""
import json
import logging
from typing import Optional, Dict, Any
from pathlib import Path
import time

import config

logger = logging.getLogger(__name__)


class StateStore:
    """Хранилище состояния для отслеживания последнего трека и времени обновления."""
    
    def __init__(self):
        self.state_file = config.STATE_FILE
        self.last_track_id: Optional[str] = None
        self.last_update_ts: float = 0
        self._load_state()
    
    def _load_state(self):
        """Загрузить состояние из файла."""
        if self.state_file.exists():
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.last_track_id = data.get("last_track_id")
                    self.last_update_ts = data.get("last_update_ts", 0)
            except Exception as e:
                logger.warning(f"Не удалось загрузить состояние: {e}")
    
    def _save_state(self):
        """Сохранить состояние в файл."""
        try:
            data = {
                "last_track_id": self.last_track_id,
                "last_update_ts": self.last_update_ts,
            }
            with open(self.state_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Не удалось сохранить состояние: {e}")
    
    def is_new_track(self, track_id: Optional[str]) -> bool:
        if track_id is None:
            return False
        
        if self.last_track_id != track_id:
            return True
        
        return False
    
    def can_update(self) -> bool:
        elapsed = time.time() - self.last_update_ts
        return elapsed >= config.MIN_UPDATE_INTERVAL
    
    def mark_track_played(self, track_id: Optional[str]):
        """Отметить трек как воспроизведенный."""
        self.last_track_id = track_id
        self._save_state()
    
    def mark_updated(self):
        """Отметить время последнего обновления профиля."""
        self.last_update_ts = time.time()
        self._save_state()
    
    def get_state(self) -> Dict[str, Any]:
        """Получить текущее состояние."""
        return {
            "last_track_id": self.last_track_id,
            "last_update_ts": self.last_update_ts,
        }

