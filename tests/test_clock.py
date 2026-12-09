import pytest

from src.core.clock import SimulationClock


def test_initial_time_is_zero():
    clock = SimulationClock()
    assert clock.current_time_ms == 0.0


def test_custom_start_time():
    clock = SimulationClock(5.0)
    assert clock.current_time_ms == 5.0


def test_advance_time():
    clock = SimulationClock()
    clock.advance_to(10.0)
    assert clock.current_time_ms == 10.0


def test_advance_to_same_time():
    clock = SimulationClock(10.0)
    clock.advance_to(10.0)
    assert clock.current_time_ms == 10.0


def test_cannot_move_backwards():
    clock = SimulationClock(10.0)

    with pytest.raises(ValueError):
        clock.advance_to(5.0)


@pytest.mark.parametrize("value", [-1, float("inf"), float("-inf"), float("nan")])
def test_rejects_invalid_time_values(value):
    with pytest.raises(ValueError):
        SimulationClock(value)


@pytest.mark.parametrize("value", ["10", None, True])
def test_rejects_non_numeric_or_boolean_time(value):
    with pytest.raises(TypeError):
        SimulationClock(value)


def test_advance_rejects_invalid_time():
    clock = SimulationClock(5.0)

    with pytest.raises(ValueError):
        clock.advance_to(-1.0)

    assert clock.current_time_ms == 5.0
