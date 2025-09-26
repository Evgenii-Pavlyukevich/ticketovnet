import json
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from ..core.config import settings

logger = logging.getLogger(__name__)


class YandexGPTService:
    """YandexGPT API client for event extraction from text"""
    
    def __init__(self):
        self.api_key = settings.YANDEX_GPT_API_KEY
        self.folder_id = settings.YANDEX_GPT_FOLDER_ID
        self.model = settings.YANDEX_GPT_MODEL
        self.base_url = "https://llm.api.cloud.yandex.net/foundationModels/v1"
        
        # Don't raise error during initialization - check when actually used
        self.configured = bool(self.api_key and self.folder_id)
        if not self.configured:
            logger.warning("YandexGPT service not configured - API key or folder ID missing")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers for YandexGPT API"""
        return {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def _build_event_extraction_prompt(self, input_text: str) -> str:
        """Build the enhanced prompt for event extraction with client service categorization"""
        return f"""Ты — высокоточный ассистент по извлечению структурированных данных из текста. Твоя задача — проанализировать текст ниже и идентифицировать абсолютно все события, у которых есть явное указание даты и времени.

ОСОБОЕ ВНИМАНИЕ к событиям работы с клиентом:
Определи события, которые относятся к процессу обслуживания клиента в пункте выдачи товаров. Это события типа:
- Товар выдан клиенту на примерку (любые формулировки: "на примерку", "примерка", "дали на примерку", "выдан для примерки" и т.д.)
- Товар возвращен с примерки (любые формулировки: "снят с примерки", "вернул с примерки", "снято с примерки", "возврат с примерки" и т.д.)
- Товар окончательно выдан (любые формулировки: "выдан", "выдано", "клиент взял", "получил товар", "товар выдан" и т.д.)
- Отказ клиента (любые формулировки: "отказ клиента", "клиент отказался", "не взял", "отказался от товара" и т.д.)
- Автоматический отказ (любые формулировки: "отказ клиента бот ВБ", "автоматический отказ", "бот отказ", "системный отказ" и т.д.)

Твой ответ должен быть исключительно в формате JSON. Не добавляй никаких пояснений, комментариев, приветствий или markdown-оберток ```json. Весь твой ответ от первого до последнего символа должен быть валидным JSON-объектом.

Структура JSON должна быть следующей: массив объектов с ключом "events". Каждый объект внутри массива должен содержать ЧЕТЫРЕ поля: "date", "time", "description" и "event_category".

Пример структуры:

{{
  "events": [
    {{
      "date": "ДД.ММ.ГГГГ",
      "time": "ЧЧ:ММ",
      "description": "Полное описание события",
      "event_category": "client_service"
    }},
    {{
      "date": "ДД.ММ.ГГГГ",
      "time": "ЧЧ:ММ",
      "description": "Полное описание другого события",
      "event_category": "general"
    }}
  ]
}}

Для каждого события определи event_category:
- "client_service" — для всех событий, связанных с обслуживанием клиента (примерка, выдача, отказ)
- "general" — для всех остальных событий (поступление товара, внутренние операции, административные действия и т.д.)

Проанализируй следующий текст:

{input_text}"""
    
    async def extract_events_from_text(self, input_text: str) -> Dict[str, Any]:
        """
        Extract events from text using YandexGPT
        
        Args:
            input_text: Raw text input from user
            
        Returns:
            Dictionary containing extracted events and metadata
        """
        if not self.configured:
            raise ValueError("YandexGPT service is not configured - API key or folder ID missing")
        
        if not input_text or not input_text.strip():
            raise ValueError("Input text cannot be empty")
        
        prompt = self._build_event_extraction_prompt(input_text)
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/{self.model}",
            "completionOptions": {
                "stream": False,
                "temperature": 0.1,  # Low temperature for consistent extraction
                "maxTokens": "2000"
            },
            "messages": [
                {
                    "role": "user",
                    "text": prompt
                }
            ]
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                logger.info("Sending request to YandexGPT API")
                
                response = await client.post(
                    f"{self.base_url}/completion",
                    headers=self._get_headers(),
                    json=payload
                )
                
                if response.status_code != 200:
                    error_msg = f"YandexGPT API error: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    raise Exception(error_msg)
                
                response_data = response.json()
                logger.info("Received response from YandexGPT API")
                
                # Extract the completion text
                if "result" not in response_data:
                    raise Exception("Invalid response format from YandexGPT API")
                
                alternatives = response_data["result"].get("alternatives", [])
                if not alternatives:
                    raise Exception("No alternatives in YandexGPT response")
                
                completion_text = alternatives[0]["message"]["text"]
                
                # Clean markdown wrapper from YandexGPT response
                completion_text = self._clean_json_response(completion_text)
                
                # Parse the JSON response from YandexGPT
                try:
                    events_data = json.loads(completion_text)
                    if "events" not in events_data:
                        raise ValueError("Response does not contain 'events' key")
                    
                    events = events_data["events"]
                    
                    # Validate event structure
                    validated_events = []
                    for i, event in enumerate(events):
                        required_fields = ["date", "time", "description"]
                        if not all(key in event for key in required_fields):
                            logger.warning(f"Event {i} missing required fields: {event}")
                            continue
                        
                        # Basic date/time validation
                        date_str = event["date"]
                        time_str = event["time"]
                        
                        if not self._validate_date_format(date_str):
                            logger.warning(f"Invalid date format: {date_str}")
                            continue
                            
                        if not self._validate_time_format(time_str):
                            logger.warning(f"Invalid time format: {time_str}")
                            continue
                        
                        # Get event category (default to "general" if not provided)
                        event_category = event.get("event_category", "general")
                        if event_category not in ["client_service", "general"]:
                            logger.warning(f"Invalid event_category '{event_category}', defaulting to 'general'")
                            event_category = "general"
                        
                        validated_events.append({
                            "date": date_str,
                            "time": time_str,
                            "description": str(event["description"]).strip(),
                            "event_category": event_category,
                            "extracted_order": i
                        })
                    
                    result = {
                        "success": True,
                        "events": validated_events,
                        "total_events": len(validated_events),
                        "raw_response": completion_text,
                        "processed_at": datetime.utcnow().isoformat()
                    }
                    
                    logger.info(f"Successfully extracted {len(validated_events)} events")
                    return result
                    
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse YandexGPT JSON response: {e}")
                    logger.error(f"Raw response: {completion_text}")
                    raise Exception(f"YandexGPT returned invalid JSON: {e}")
                    
        except httpx.TimeoutException:
            logger.error("YandexGPT API request timed out")
            raise Exception("YandexGPT API request timed out")
        except httpx.RequestError as e:
            logger.error(f"YandexGPT API request error: {e}")
            raise Exception(f"Failed to connect to YandexGPT API: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in YandexGPT service: {e}")
            raise
    
    def _clean_json_response(self, raw_text: str) -> str:
        """Clean YandexGPT response by removing markdown code blocks"""
        text = raw_text.strip()
        if text.startswith("```") and text.endswith("```"):
            # Remove markdown wrapper while preserving JSON content
            lines = text.split("\n")
            if lines[0].strip() == "```" and lines[-1].strip() == "```":
                text = "\n".join(lines[1:-1])
            elif lines[0].strip().startswith("```") and lines[-1].strip() == "```":
                # Handle ```json format
                text = "\n".join(lines[1:-1])
        return text.strip()
    
    def _validate_date_format(self, date_str: str) -> bool:
        """Validate date format (ДД.ММ.ГГГГ)"""
        try:
            parts = date_str.split('.')
            if len(parts) != 3:
                return False
            
            day, month, year = parts
            if len(day) != 2 or len(month) != 2 or len(year) != 4:
                return False
            
            # Try to parse as actual date
            datetime.strptime(date_str, "%d.%m.%Y")
            return True
        except (ValueError, AttributeError):
            return False
    
    def _validate_time_format(self, time_str: str) -> bool:
        """Validate time format (ЧЧ:ММ)"""
        try:
            parts = time_str.split(':')
            if len(parts) != 2:
                return False
            
            hour, minute = parts
            if len(hour) != 2 or len(minute) != 2:
                return False
            
            # Validate ranges
            hour_int = int(hour)
            minute_int = int(minute)
            
            return 0 <= hour_int <= 23 and 0 <= minute_int <= 59
        except (ValueError, AttributeError):
            return False
    
    def calculate_video_time_range(self, event_time: str, duration_minutes: int = 1) -> Dict[str, str]:
        """
        Calculate video start and end times (±duration_minutes from event time)
        
        Args:
            event_time: Event time in ЧЧ:ММ format
            duration_minutes: Minutes to add/subtract (default: 1)
            
        Returns:
            Dictionary with start_time and end_time
        """
        try:
            hour, minute = map(int, event_time.split(':'))
            
            # Calculate start time (event_time - duration_minutes)
            start_minutes = hour * 60 + minute - duration_minutes
            if start_minutes < 0:
                start_minutes = 0  # Don't go before midnight
            
            start_hour = start_minutes // 60
            start_min = start_minutes % 60
            
            # Calculate end time (event_time + duration_minutes)
            end_minutes = hour * 60 + minute + duration_minutes
            if end_minutes >= 24 * 60:
                end_minutes = 24 * 60 - 1  # Don't go past midnight
            
            end_hour = end_minutes // 60
            end_min = end_minutes % 60
            
            return {
                "start_time": f"{start_hour:02d}:{start_min:02d}",
                "end_time": f"{end_hour:02d}:{end_min:02d}"
            }
            
        except Exception as e:
            logger.error(f"Error calculating video time range: {e}")
            # Fallback to original time ± 1 minute
            return {
                "start_time": event_time,
                "end_time": event_time
            }


# Global service instance
yandex_gpt_service = YandexGPTService()