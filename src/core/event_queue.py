import heapq
from itertools import count
from typing import Any, Dict, Optional, Union

from .event import Event, EventRequest


class EventQueue:
    """Future Event List for the discrete-event simulation."""

    def __init__(self) -> None:
        self._heap = []
        self._sequence = count()
        self._active: Dict[int, Event] = {}
        self._cancelled = set()

    def schedule(
        self,
        time_ms: float,
        event_type: str,
        priority: int = 0,
        node_id: Optional[int] = None,
        frame_id: Optional[Union[str, int]] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Create and schedule an event. Returns the scheduled Event."""
        event = Event(
            time_ms=time_ms,
            priority=priority,
            sequence=next(self._sequence),
            event_type=event_type,
            node_id=node_id,
            frame_id=frame_id,
            payload={} if payload is None else payload,
        )
        heapq.heappush(self._heap, event)
        self._active[event.sequence] = event
        return event

    def schedule_request(self, request: EventRequest) -> Event:
        """Insert an EventRequest into the queue and assign its sequence."""
        if not isinstance(request, EventRequest):
            raise ValueError("request must be an EventRequest")

        return self.schedule(
            time_ms=request.time_ms,
            event_type=request.event_type,
            priority=request.priority,
            node_id=request.node_id,
            frame_id=request.frame_id,
            payload=request.payload,
        )

    def cancel(self, event: Union[Event, int]) -> bool:
        """Cancel an event by Event object or sequence number."""
        sequence = event.sequence if isinstance(event, Event) else event

        if sequence not in self._active:
            return False

        self._active.pop(sequence)
        self._cancelled.add(sequence)
        return True

    def _discard_cancelled_head(self) -> None:
        while self._heap and self._heap[0].sequence in self._cancelled:
            event = heapq.heappop(self._heap)
            self._cancelled.discard(event.sequence)

    def pop(self) -> Event:
        """Remove and return the next active event."""
        self._discard_cancelled_head()

        if not self._heap:
            raise IndexError("pop from empty EventQueue")

        event = heapq.heappop(self._heap)
        self._active.pop(event.sequence, None)
        return event

    def peek(self) -> Event:
        """Return the next active event without removing it."""
        self._discard_cancelled_head()

        if not self._heap:
            raise IndexError("peek from empty EventQueue")

        return self._heap[0]

    def is_empty(self) -> bool:
        return len(self._active) == 0

    def __len__(self) -> int:
        return len(self._active)
