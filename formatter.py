"""Форматирование текста для профиля."""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class Formatter:
    """Класс для форматирования текста с учетом лимитов."""
    
    def __init__(self, user_fields: Optional[Dict[str, Any]] = None):
        self.user_fields = user_fields or {}
        self.field_limits = {
            "status": 64,
            "about": 500,
            "signature": 1000,
        }
    
    def format_template(self, template: str, track_data: Dict[str, Any]) -> str:
        try:
            return template.format(
                track=track_data.get("track_name", "Unknown"),
                artist=track_data.get("artists", "Unknown"),
                album=track_data.get("album_name", ""),
                url=track_data.get("track_url", ""),
                cover=track_data.get("album_cover_url", ""),
            )
        except KeyError as e:
            logger.warning(f"Отсутствует ключ в шаблоне: {e}")
            return template
        except Exception as e:
            logger.error(f"Ошибка форматирования шаблона: {e}")
            return template
    
    def truncate_field(self, text: str, field_name: str) -> str:
        limit = self.field_limits.get(field_name, 500)
        if len(text) <= limit:
            return text
        truncated = text[:limit - 3] + "..."
        logger.warning(f"Поле {field_name} обрезано до {limit} символов")
        return truncated
    
    def format_status(self, track_data: Dict[str, Any], template: str) -> str:
        """Форматировать статус."""
        formatted = self.format_template(template, track_data)
        return self.truncate_field(formatted, "status")
    
    def format_about(self, track_data: Dict[str, Any], template: str) -> str:
        """Форматировать поле 'О себе'."""
        formatted = self.format_template(template, track_data)
        return self.truncate_field(formatted, "about")
    
    def format_signature(self, track_data: Dict[str, Any], template: str) -> str:
        """Форматировать подпись."""
        formatted = self.format_template(template, track_data)
        return self.truncate_field(formatted, "signature")
    
    def prepare_profile_update(
        self,
        track_data: Dict[str, Any],
        status_template: str,
        about_template: Optional[str] = None,
        signature_template: Optional[str] = None,
    ) -> Dict[str, str]:
        fields = {}
        if status_template:
            fields["user_title"] = self.format_status(track_data, status_template)
        
        if about_template:
            fields["about"] = self.format_about(track_data, about_template)
        
        if signature_template:
            fields["signature"] = self.format_signature(track_data, signature_template)
        
        return fields

