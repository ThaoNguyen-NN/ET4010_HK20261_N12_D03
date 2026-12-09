import pytest

from src.traffic.rng import RNG


def test_same_seed_produces_same_sequence():
    rng1 = RNG(seed=42)
    rng2 = RNG(seed=42)
    assert [rng1.random() for _ in range(10)] == [
        rng2.random() for _ in range(10)
    ]


def test_different_seeds_produce_different_sequences():
    rng1 = RNG(seed=42)
    rng2 = RNG(seed=123)
    assert [rng1.random() for _ in range(10)] != [
        rng2.random() for _ in range(10)
    ]


def test_random_range():
    rng = RNG(seed=42)
    for _ in range(1000):
        value = rng.random()
        assert 0 <= value < 1


def test_exponential_non_negative():
    rng = RNG(seed=42)
    for _ in range(1000):
        assert rng.exponential(rate=0.5) >= 0


def test_exponential_reproducibility():
    rng1 = RNG(seed=42)
    rng2 = RNG(seed=42)
    assert [rng1.exponential(0.5) for _ in range(10)] == [
        rng2.exponential(0.5) for _ in range(10)
    ]


@pytest.mark.parametrize("rate", [0, -1, float("inf"), float("nan")])
def test_invalid_rate(rate):
    rng = RNG(seed=42)
    with pytest.raises(ValueError):
        rng.exponential(rate)


@pytest.mark.parametrize("seed", [True, 1.5, "42"])
def test_invalid_seed(seed):
    with pytest.raises(ValueError):
        RNG(seed=seed)
