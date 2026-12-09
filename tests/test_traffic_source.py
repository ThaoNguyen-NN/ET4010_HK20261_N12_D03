import pytest

from src.core.event import Event
from src.traffic.rng import RNG
from src.traffic.traffic_source import TrafficSource


@pytest.fixture
def poisson_config():
    return {
        "id": "TRAFFIC_TEST",
        "num_nodes": 2,
        "is_saturated": False,
        "t_sim_ms": 1000.0,
        "t_warmup_ms": 0.0,
        "max_retries": 3,
        "protocol": "CSMA_CD",
        "seed": 42,
        "channel": {
            "data_rate_bps": 1_000_000,
            "propagation_delay_ms": 0.1,
        },
        "traffic": {
            "model": "POISSON",
            "frame_size_bits": 1000,
            "offered_load": 0.5,
        },
        "protocol_config": {},
    }


def make_source(config, seed=42):
    source = TrafficSource()
    rng_by_node = {
        node_id: RNG(seed + node_id)
        for node_id in range(config["num_nodes"])
    }
    source.initialize(config, rng_by_node)
    return source


def test_initial_requests_one_per_node(poisson_config):
    source = make_source(poisson_config)

    requests = source.get_initial_event_requests()

    assert len(requests) == poisson_config["num_nodes"]
    assert {request.node_id for request in requests} == {0, 1}
    assert all(request.event_type == "FRAME_GENERATE" for request in requests)
    assert all(request.time_ms >= 0 for request in requests)


def test_same_seed_produces_same_initial_requests(poisson_config):
    source1 = make_source(poisson_config, seed=42)
    source2 = make_source(poisson_config, seed=42)

    requests1 = source1.get_initial_event_requests()
    requests2 = source2.get_initial_event_requests()

    assert [
        (r.time_ms, r.node_id, r.event_type) for r in requests1
    ] == [
        (r.time_ms, r.node_id, r.event_type) for r in requests2
    ]


def test_different_seed_changes_poisson_arrivals(poisson_config):
    source1 = make_source(poisson_config, seed=42)
    source2 = make_source(poisson_config, seed=100)

    requests1 = source1.get_initial_event_requests()
    requests2 = source2.get_initial_event_requests()

    assert [r.time_ms for r in requests1] != [
        r.time_ms for r in requests2
    ]


def test_frame_generate_returns_traffic_update(poisson_config):
    source = make_source(poisson_config)
    request = source.get_initial_event_requests()[0]

    event = Event(
        time_ms=request.time_ms,
        priority=request.priority,
        sequence=0,
        event_type=request.event_type,
        node_id=request.node_id,
        frame_id=request.frame_id,
        payload=request.payload,
    )

    update = source.on_frame_generate(event, event.time_ms)

    assert len(update.frames) == 1
    assert update.frames[0].node_id == event.node_id
    assert update.frames[0].t_gen_ms == event.time_ms
    assert update.frames[0].frame_size_bits == 1000
    assert len(update.event_requests) == 1
    assert update.event_requests[0].event_type == "FRAME_GENERATE"
    assert update.event_requests[0].node_id == event.node_id
    assert update.event_requests[0].time_ms > event.time_ms


def test_poisson_finalized_does_not_create_immediate_frame(poisson_config):
    source = make_source(poisson_config)

    update = source.on_frame_finalized(node_id=0, current_time_ms=10.0)

    assert update.frames == []
    assert update.event_requests == []


def test_initialize_requires_rng_mapping(poisson_config):
    source = TrafficSource()

    with pytest.raises((ValueError, TypeError)):
        source.initialize(poisson_config, {})


def test_invalid_current_time(poisson_config):
    source = make_source(poisson_config)
    request = source.get_initial_event_requests()[0]

    event = Event(
        time_ms=request.time_ms,
        priority=request.priority,
        sequence=0,
        event_type=request.event_type,
        node_id=request.node_id,
        frame_id=request.frame_id,
        payload=request.payload,
    )

    with pytest.raises(ValueError):
        source.on_frame_generate(event, -1.0)
