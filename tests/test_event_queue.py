import pytest

from src.core.event import Event
from src.core.event_queue import EventQueue


def test_event_ordering_by_time():
    queue = EventQueue()
    queue.schedule(5.0, "TX_START")
    queue.schedule(2.0, "GEN")
    assert queue.pop().event_type == "GEN"
    assert queue.pop().event_type == "TX_START"


def test_priority_ordering():
    queue = EventQueue()
    queue.schedule(1.0, "LOW", priority=5)
    queue.schedule(1.0, "HIGH", priority=1)
    assert queue.pop().event_type == "HIGH"
    assert queue.pop().event_type == "LOW"


def test_sequence_ordering():
    queue = EventQueue()
    first = queue.schedule(1.0, "FIRST", priority=1)
    second = queue.schedule(1.0, "SECOND", priority=1)
    assert first.sequence < second.sequence
    assert queue.pop().event_type == "FIRST"
    assert queue.pop().event_type == "SECOND"


def test_cancel_event():
    queue = EventQueue()
    cancelled = queue.schedule(1.0, "CANCELLED")
    queue.schedule(2.0, "KEEP")
    assert queue.cancel(cancelled) is True
    assert queue.cancel(cancelled) is False
    assert len(queue) == 1
    assert queue.pop().event_type == "KEEP"
    assert queue.is_empty()


def test_peek_does_not_remove_event():
    queue = EventQueue()
    queue.schedule(1.0, "GEN")
    assert queue.peek().event_type == "GEN"
    assert len(queue) == 1
    assert queue.pop().event_type == "GEN"
    assert queue.is_empty()


def test_invalid_event_time():
    with pytest.raises(ValueError):
        Event(time_ms=-1, priority=0, sequence=0, event_type="GEN")
    with pytest.raises(ValueError):
        Event(time_ms=float("inf"), priority=0, sequence=0, event_type="GEN")


def test_pop_empty_queue():
    queue = EventQueue()
    with pytest.raises(IndexError):
        queue.pop()
