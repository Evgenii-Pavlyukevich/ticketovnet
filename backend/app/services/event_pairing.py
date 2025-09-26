import logging
import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ClientServiceEventPairing:
    """Service for pairing client service events into interaction sessions"""
    
    # Event type patterns for classification
    FITTING_START_KEYWORDS = [
        "на примерку", "примерка", "дали на примерку", "выдан для примерки",
        "клиент примеряет", "товар на примерку", "для примерки"
    ]
    
    FITTING_END_KEYWORDS = [
        "снят с примерки", "снято с примерки", "вернул с примерки", 
        "возврат с примерки", "убрал с примерки"
    ]
    
    DELIVERED_KEYWORDS = [
        "выдан", "выдано", "клиент взял", "получил товар", "товар выдан",
        "взял товар", "забрал товар", "покупка"
    ]
    
    REFUSED_KEYWORDS = [
        "отказ клиента", "клиент отказался", "не взял", "отказался от товара",
        "не подошло", "не понравился", "отказ"
    ]
    
    AUTO_REFUSED_KEYWORDS = [
        "отказ клиента бот ВБ", "автоматический отказ", "бот отказ", 
        "системный отказ", "автоотказ"
    ]

    def classify_client_service_event_type(self, event_description: str) -> Optional[str]:
        """
        Classify client service event into specific type
        
        Args:
            event_description: Event description text
            
        Returns:
            Event type string or None if not a client service event
        """
        desc_lower = event_description.lower()
        
        # Check each category
        for keyword in self.FITTING_START_KEYWORDS:
            if keyword in desc_lower:
                return "fitting_start"
        
        for keyword in self.FITTING_END_KEYWORDS:
            if keyword in desc_lower:
                return "fitting_end"
        
        for keyword in self.DELIVERED_KEYWORDS:
            if keyword in desc_lower:
                return "delivered"
        
        for keyword in self.REFUSED_KEYWORDS:
            if keyword in desc_lower:
                return "refused"
        
        for keyword in self.AUTO_REFUSED_KEYWORDS:
            if keyword in desc_lower:
                return "auto_refused"
        
        return None

    def pair_client_service_events(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Pair client service events into interaction sessions
        
        Args:
            events: List of event dictionaries with event_category, date, time, description
            
        Returns:
            Dictionary containing paired sessions and unpaired events
        """
        # Filter client service events
        client_events = [
            event for event in events 
            if event.get("event_category") == "client_service"
        ]
        
        if not client_events:
            return {
                "paired_sessions": [],
                "unpaired_client_events": [],
                "general_events": [e for e in events if e.get("event_category") == "general"]
            }
        
        logger.info(f"Pairing {len(client_events)} client service events")
        
        # Classify and sort events by datetime
        classified_events = []
        for event in client_events:
            event_type = self.classify_client_service_event_type(event["description"])
            if event_type:
                event_datetime = self._parse_event_datetime(event["date"], event["time"])
                classified_events.append({
                    **event,
                    "event_type": event_type,
                    "event_datetime": event_datetime
                })
        
        # Sort by datetime
        classified_events.sort(key=lambda x: x["event_datetime"])
        
        # Pair events into sessions
        paired_sessions = []
        unpaired_events = []
        i = 0
        
        while i < len(classified_events):
            current_event = classified_events[i]
            
            if current_event["event_type"] == "fitting_start":
                # Look for corresponding end event
                end_event, end_index = self._find_matching_end_event(
                    classified_events, i + 1, current_event["event_datetime"]
                )
                
                if end_event:
                    # Create paired session
                    session = self._create_interaction_session(current_event, end_event)
                    paired_sessions.append(session)
                    logger.info(f"Paired session: {current_event['description']} → {end_event['description']}")
                    
                    # Skip the end event in next iteration
                    if end_index == i + 1:
                        i += 2  # Both events are consecutive
                    else:
                        # Mark end event as processed and continue
                        classified_events[end_index]["processed"] = True
                        i += 1
                else:
                    # No matching end event found
                    unpaired_events.append(current_event)
                    i += 1
            else:
                # Not a start event or already processed
                if not current_event.get("processed"):
                    unpaired_events.append(current_event)
                i += 1
        
        result = {
            "paired_sessions": paired_sessions,
            "unpaired_client_events": [
                {k: v for k, v in event.items() if k != "processed"} 
                for event in unpaired_events
            ],
            "general_events": [e for e in events if e.get("event_category") == "general"]
        }
        
        logger.info(f"Pairing complete: {len(paired_sessions)} sessions, {len(unpaired_events)} unpaired events")
        return result
    
    def _find_matching_end_event(
        self, 
        events: List[Dict[str, Any]], 
        start_index: int, 
        start_datetime: datetime
    ) -> Tuple[Optional[Dict[str, Any]], Optional[int]]:
        """
        Find the next appropriate end event for a fitting_start event
        
        Args:
            events: List of classified events
            start_index: Index to start searching from
            start_datetime: Datetime of the start event
            
        Returns:
            Tuple of (end_event, index) or (None, None) if not found
        """
        # Look for end events - no time limit as WB can automatically push "отказ клиента (бот ВБ)" 
        # after 14 days or longer, and this should be treated as the natural ending marker
        
        for i in range(start_index, len(events)):
            event = events[i]
            
            # Skip already processed events
            if event.get("processed"):
                continue
            
            # Check if it's an appropriate end event
            if event["event_type"] in ["fitting_end", "delivered", "refused", "auto_refused"]:
                # Only check that it's chronologically after the start event
                if event["event_datetime"] >= start_datetime:
                    return event, i
        
        return None, None
    
    def _create_interaction_session(
        self, 
        start_event: Dict[str, Any], 
        end_event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create an interaction session from start and end events
        
        Args:
            start_event: The fitting start event
            end_event: The corresponding end event
            
        Returns:
            Interaction session dictionary
        """
        session_id = str(uuid.uuid4())
        
        # Calculate video time range
        start_time = start_event["time"]
        end_time = end_event["time"]
        
        # Add buffer time (30 seconds before start, 30 seconds after end)
        video_start = self._subtract_minutes_from_time(start_time, 0.5)  # 30 seconds before
        video_end = self._add_minutes_to_time(end_time, 0.5)  # 30 seconds after
        
        # Determine session outcome
        session_type = self._determine_session_outcome(end_event["event_type"])
        
        return {
            "session_id": session_id,
            "session_type": session_type,
            "start_event": start_event,
            "end_event": end_event,
            "video_date": start_event["date"],  # Use start event date
            "video_start_time": video_start,
            "video_end_time": video_end,
            "duration_minutes": self._calculate_duration_minutes(
                start_event["event_datetime"], 
                end_event["event_datetime"]
            ),
            "description": f"{start_event['description']} → {end_event['description']}"
        }
    
    def _determine_session_outcome(self, end_event_type: str) -> str:
        """Determine the outcome type of an interaction session"""
        outcome_map = {
            "fitting_end": "returned_for_later",
            "delivered": "purchased",
            "refused": "refused",
            "auto_refused": "auto_refused"
        }
        return outcome_map.get(end_event_type, "unknown")
    
    def _parse_event_datetime(self, date_str: str, time_str: str) -> datetime:
        """Parse event date and time into datetime object"""
        try:
            return datetime.strptime(f"{date_str} {time_str}", "%d.%m.%Y %H:%M")
        except ValueError as e:
            logger.error(f"Failed to parse datetime: {date_str} {time_str} - {e}")
            # Return a default datetime for sorting purposes
            return datetime(2000, 1, 1)
    
    def _calculate_duration_minutes(self, start_dt: datetime, end_dt: datetime) -> int:
        """Calculate duration in minutes between two datetimes"""
        duration = end_dt - start_dt
        return max(0, int(duration.total_seconds() // 60))
    
    def _subtract_minutes_from_time(self, time_str: str, minutes: float) -> str:
        """Subtract minutes from time string, return formatted time"""
        try:
            hour, minute = map(int, time_str.split(':'))
            total_minutes = hour * 60 + minute - int(minutes * 60)
            
            if total_minutes < 0:
                total_minutes = 0
            
            new_hour = total_minutes // 60
            new_minute = total_minutes % 60
            
            return f"{new_hour:02d}:{new_minute:02d}"
        except Exception:
            return time_str  # Return original on error
    
    def _add_minutes_to_time(self, time_str: str, minutes: float) -> str:
        """Add minutes to time string, return formatted time"""
        try:
            hour, minute = map(int, time_str.split(':'))
            total_minutes = hour * 60 + minute + int(minutes * 60)
            
            if total_minutes >= 24 * 60:
                total_minutes = 24 * 60 - 1  # Cap at 23:59
            
            new_hour = total_minutes // 60
            new_minute = total_minutes % 60
            
            return f"{new_hour:02d}:{new_minute:02d}"
        except Exception:
            return time_str  # Return original on error


# Global service instance
event_pairing_service = ClientServiceEventPairing()