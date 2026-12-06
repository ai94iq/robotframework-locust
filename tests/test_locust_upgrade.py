"""Behavior the library relies on from Locust 2.48: clamped percentiles, UTF-8 CSV, task control."""

from pathlib import Path
from typing import Any

import locust
import pytest
from locust.env import Environment
from locust.exception import RescheduleTask, StopUser

from LocustLibrary import users
from LocustLibrary.reporting import write_csv_report

LOCUST_VERSION = tuple(int(part) for part in locust.__version__.split(".")[:2])
needs_248 = pytest.mark.skipif(LOCUST_VERSION < (2, 48), reason="behavior added in Locust 2.48")


def _environment_with_runner() -> Environment:
    env = Environment()
    env.create_local_runner()
    return env


@needs_248
def test_percentile_stays_below_max() -> None:
    env = _environment_with_runner()
    env.stats.log_request("GET", "/slow", 1999, 1)
    total = env.stats.total
    assert total.get_response_time_percentile(0.95) <= total.max_response_time


@needs_248
@pytest.mark.parametrize("control", [StopUser, RescheduleTask])
def test_task_control_is_not_a_failure(control: type[Exception], monkeypatch: Any) -> None:
    env = _environment_with_runner()

    def raise_control(*_args: object) -> None:
        raise control()

    monkeypatch.setattr(users, "_call_keyword", raise_control)
    with pytest.raises(control):
        users._measure_keyword(type("User", (), {"environment": env})(), "Open Cart")
    assert env.stats.total.num_failures == 0


def test_csv_keeps_non_ascii_names(tmp_path: Path) -> None:
    env = _environment_with_runner()
    env.stats.log_request("GET", "/café", 12, 1)
    base = write_csv_report(env, "out", output_dir=str(tmp_path))
    raw = Path(base + "_stats.csv").read_bytes()
    assert "/café".encode() in raw
    assert b"\r\r\n" not in raw
    header = raw.decode("utf-8").splitlines()[0]
    assert all(label in header for label in ("50%", "95%", "99.9%"))
