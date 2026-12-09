from math import isfinite
from typing import Any, Mapping

from src.core.config import validate_config
from src.core.event import EventRequest, Frame, TrafficUpdate

FRAME_GENERATE = "FRAME_GENERATE"
FRAME_GENERATE_PRIORITY = 10


class TrafficSource:
    """Generate frames and EventRequests without accessing the EventQueue."""

    def __init__(self) -> None:
        self.config: dict[str, Any] | None = None
        self.rng_by_node: dict[int, Any] = {}
        self.frame_counters: dict[int, int] = {}
        self._initialized = False

    def initialize(self, config: dict[str, Any], rng_by_node: Mapping[int, Any]) -> None:
        validated = validate_config(config)
        num_nodes = validated["num_nodes"]

        if not isinstance(rng_by_node, Mapping):
            raise ValueError("rng_by_node must be a mapping")

        expected_nodes = set(range(num_nodes))
        if set(rng_by_node.keys()) != expected_nodes:
            raise ValueError("rng_by_node must contain exactly one RNG for each node_id")

        for node_id, rng in rng_by_node.items():
            if not callable(getattr(rng, "exponential", None)):
                raise ValueError(f"RNG for node {node_id} must provide exponential(rate)")

        self.config = validated
        self.rng_by_node = dict(rng_by_node)
        self.frame_counters = {node_id: 0 for node_id in range(num_nodes)}
        self._initialized = True

    def _require_initialized(self) -> dict[str, Any]:
        if not self._initialized or self.config is None:
            raise RuntimeError("TrafficSource.initialize() must be called first")
        return self.config

    def _new_frame(self, node_id: int, time_ms: float) -> Frame:
        config = self._require_initialized()
        if isinstance(node_id, bool) or not isinstance(node_id, int):
            raise ValueError("node_id must be an integer")
        if not 0 <= node_id < config["num_nodes"]:
            raise ValueError("node_id is out of range")
        if isinstance(time_ms, bool) or not isinstance(time_ms, (int, float)) or not isfinite(time_ms) or time_ms < 0:
            raise ValueError("time_ms must be finite and >= 0")

        self.frame_counters[node_id] += 1
        frame_id = f"{node_id}-{self.frame_counters[node_id]}"
        return Frame(
            frame_id=frame_id,
            node_id=node_id,
            t_gen_ms=float(time_ms),
            frame_size_bits=config["traffic"]["frame_size_bits"],
        )

    def _request(self, node_id: int, time_ms: float) -> EventRequest:
        return EventRequest(
            time_ms=float(time_ms),
            priority=FRAME_GENERATE_PRIORITY,
            event_type=FRAME_GENERATE,
            node_id=node_id,
            frame_id=None,
            payload={},
        )

    def get_initial_event_requests(self) -> list[EventRequest]:
        config = self._require_initialized()
        traffic = config["traffic"]
        model = traffic["model"]
        requests: list[EventRequest] = []

        if model == "SATURATED":
            return [self._request(node_id, 0.0) for node_id in range(config["num_nodes"])]

        if model == "POISSON":
            lambda_total_per_ms = (
                traffic["offered_load"]
                * config["channel"]["data_rate_bps"]
                / traffic["frame_size_bits"]
                / 1000.0
            )
            lambda_node_per_ms = lambda_total_per_ms / config["num_nodes"]

            for node_id in range(config["num_nodes"]):
                delay_ms = self.rng_by_node[node_id].exponential(lambda_node_per_ms)
                requests.append(self._request(node_id, delay_ms))
            return requests

        if model == "SCHEDULED":
            for arrival in traffic["arrivals"]:
                requests.append(self._request(arrival["node_id"], arrival["time_ms"]))
            return requests

        raise ValueError(f"Unsupported traffic model: {model}")

    def on_frame_generate(self, event: Any, current_time_ms: float) -> TrafficUpdate:
        config = self._require_initialized()
        node_id = getattr(event, "node_id", None)
        frame = self._new_frame(node_id, current_time_ms)
        event_requests: list[EventRequest] = []

        if config["traffic"]["model"] == "POISSON":
            lambda_total_per_ms = (
                config["traffic"]["offered_load"]
                * config["channel"]["data_rate_bps"]
                / config["traffic"]["frame_size_bits"]
                / 1000.0
            )
            rate = lambda_total_per_ms / config["num_nodes"]
            delay_ms = self.rng_by_node[node_id].exponential(rate)
            next_time_ms = current_time_ms + delay_ms
            if next_time_ms < config["t_sim_ms"]:
                event_requests.append(self._request(node_id, next_time_ms))

        return TrafficUpdate(frames=[frame], event_requests=event_requests)

    def on_frame_finalized(self, node_id: int, current_time_ms: float) -> TrafficUpdate:
        config = self._require_initialized()

        if config["traffic"]["model"] != "SATURATED":
            return TrafficUpdate(frames=[], event_requests=[])

        frame = self._new_frame(node_id, current_time_ms)
        return TrafficUpdate(frames=[frame], event_requests=[])
