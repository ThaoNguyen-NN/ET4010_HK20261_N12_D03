import copy
import pytest

from src.core.config import validate_config


@pytest.fixture
def valid_config():
    return {
        "id": "SCEN_TEST",
        "num_nodes": 5,
        "is_saturated": False,
        "t_sim_ms": 1000.0,
        "t_warmup_ms": 100.0,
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


def test_valid_config(valid_config):
    result = validate_config(valid_config)
    assert result == valid_config
    assert result is not valid_config
    assert result["channel"] is not valid_config["channel"]


def test_missing_field(valid_config):
    del valid_config["num_nodes"]
    with pytest.raises(ValueError, match="num_nodes"):
        validate_config(valid_config)


def test_config_must_be_dictionary():
    with pytest.raises(ValueError, match="dictionary"):
        validate_config(None)


@pytest.mark.parametrize("value", [0, -1, 1.5, True])
def test_invalid_num_nodes(valid_config, value):
    valid_config["num_nodes"] = value
    with pytest.raises(ValueError, match="num_nodes"):
        validate_config(valid_config)


@pytest.mark.parametrize("value", [0, 1, "true", None])
def test_invalid_is_saturated(valid_config, value):
    valid_config["is_saturated"] = value
    with pytest.raises(ValueError, match="is_saturated"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "value", [0, -1, float("inf"), float("nan"), True]
)
def test_invalid_simulation_duration(valid_config, value):
    valid_config["t_sim_ms"] = value
    with pytest.raises(ValueError, match="t_sim_ms"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "value", [-1, 1000, float("inf"), float("nan"), True]
)
def test_invalid_warmup_duration(valid_config, value):
    valid_config["t_warmup_ms"] = value
    with pytest.raises(ValueError, match="t_warmup_ms"):
        validate_config(valid_config)


@pytest.mark.parametrize("value", [-1, 1.5, True])
def test_invalid_max_retries(valid_config, value):
    valid_config["max_retries"] = value
    with pytest.raises(ValueError, match="max_retries"):
        validate_config(valid_config)


def test_warmup_equal_to_simulation_duration(valid_config):
    valid_config["t_warmup_ms"] = valid_config["t_sim_ms"]
    with pytest.raises(ValueError, match="less than"):
        validate_config(valid_config)


def test_invalid_protocol(valid_config):
    valid_config["protocol"] = "UNKNOWN"
    with pytest.raises(ValueError, match="protocol"):
        validate_config(valid_config)


def test_invalid_seed(valid_config):
    valid_config["seed"] = True
    with pytest.raises(ValueError, match="seed"):
        validate_config(valid_config)


def test_invalid_channel_data_rate(valid_config):
    valid_config["channel"]["data_rate_bps"] = 0
    with pytest.raises(ValueError, match="data_rate_bps"):
        validate_config(valid_config)


def test_invalid_traffic_model(valid_config):
    valid_config["traffic"]["model"] = "UNKNOWN"
    with pytest.raises(ValueError, match="model"):
        validate_config(valid_config)


def test_saturation_must_match_traffic_model(valid_config):
    valid_config["is_saturated"] = True
    with pytest.raises(ValueError):
        validate_config(valid_config)


def test_saturated_config(valid_config):
    valid_config["is_saturated"] = True
    valid_config["traffic"]["model"] = "SATURATED"
    valid_config["traffic"].pop("offered_load")
    assert validate_config(valid_config)["traffic"]["model"] == "SATURATED"


def test_returned_config_is_independent(valid_config):
    result = validate_config(valid_config)
    result["channel"]["data_rate_bps"] = 123
    assert valid_config["channel"]["data_rate_bps"] == 1_000_000
