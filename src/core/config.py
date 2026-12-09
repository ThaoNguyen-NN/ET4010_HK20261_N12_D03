from copy import deepcopy
from math import isfinite
from typing import Any

PROTOCOLS = {"CSMA_CD", "PURE_ALOHA", "SLOTTED_ALOHA"}
TRAFFIC_MODELS = {"SATURATED", "POISSON", "SCHEDULED"}

def _number(value: Any, name: str, *, minimum: float, exclusive: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")
    if value <= minimum if exclusive else value < minimum:
        op = ">" if exclusive else ">="
        raise ValueError(f"{name} must be {op} {minimum}")

def _positive_int(value: Any, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")

def validate_config(config: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(config, dict):
        raise ValueError("config must be a dictionary")

    required = {
        "id", "num_nodes", "is_saturated", "t_sim_ms",
        "t_warmup_ms", "max_retries", "protocol", "seed",
        "channel", "traffic", "protocol_config",
    }
    missing = required - config.keys()
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(sorted(missing))}")

    if not isinstance(config["id"], str) or not config["id"].strip():
        raise ValueError("id must be a non-empty string")

    _positive_int(config["num_nodes"], "num_nodes")

    if not isinstance(config["is_saturated"], bool):
        raise ValueError("is_saturated must be a boolean")

    _number(config["t_sim_ms"], "t_sim_ms", minimum=0, exclusive=True)
    _number(config["t_warmup_ms"], "t_warmup_ms", minimum=0)
    if config["t_warmup_ms"] >= config["t_sim_ms"]:
        raise ValueError("t_warmup_ms must be less than t_sim_ms")

    retries = config["max_retries"]
    if isinstance(retries, bool) or not isinstance(retries, int) or retries < 0:
        raise ValueError("max_retries must be an integer >= 0")

    if config["protocol"] not in PROTOCOLS:
        raise ValueError(f"protocol must be one of {sorted(PROTOCOLS)}")

    seed = config["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")

    channel = config["channel"]
    if not isinstance(channel, dict):
        raise ValueError("channel must be a dictionary")
    for key in ("data_rate_bps", "propagation_delay_ms"):
        if key not in channel:
            raise ValueError(f"Missing required channel field: {key}")
    _number(channel["data_rate_bps"], "channel.data_rate_bps", minimum=0, exclusive=True)
    _number(channel["propagation_delay_ms"], "channel.propagation_delay_ms", minimum=0)

    traffic = config["traffic"]
    if not isinstance(traffic, dict):
        raise ValueError("traffic must be a dictionary")
    for key in ("model", "frame_size_bits"):
        if key not in traffic:
            raise ValueError(f"Missing required traffic field: {key}")

    model = traffic["model"]
    if model not in TRAFFIC_MODELS:
        raise ValueError(f"traffic.model must be one of {sorted(TRAFFIC_MODELS)}")
    _positive_int(traffic["frame_size_bits"], "traffic.frame_size_bits")

    if config["is_saturated"] != (model == "SATURATED"):
        raise ValueError("is_saturated must be True if and only if traffic.model is SATURATED")

    if model == "POISSON":
        if "offered_load" not in traffic:
            raise ValueError("Missing required traffic field: offered_load")
        _number(traffic["offered_load"], "traffic.offered_load", minimum=0, exclusive=True)

    if model == "SCHEDULED":
        if "arrivals" not in traffic or not isinstance(traffic["arrivals"], list):
            raise ValueError("traffic.arrivals must be a list")
        for i, arrival in enumerate(traffic["arrivals"]):
            if not isinstance(arrival, dict):
                raise ValueError(f"traffic.arrivals[{i}] must be a dictionary")
            if "time_ms" not in arrival or "node_id" not in arrival:
                raise ValueError(f"traffic.arrivals[{i}] requires time_ms and node_id")
            _number(arrival["time_ms"], f"traffic.arrivals[{i}].time_ms", minimum=0)
            node_id = arrival["node_id"]
            if isinstance(node_id, bool) or not isinstance(node_id, int):
                raise ValueError(f"traffic.arrivals[{i}].node_id must be an integer")
            if not 0 <= node_id < config["num_nodes"]:
                raise ValueError(f"traffic.arrivals[{i}].node_id is out of range")

    protocol_config = config["protocol_config"]
    if not isinstance(protocol_config, dict):
        raise ValueError("protocol_config must be a dictionary")

    return deepcopy(config)
