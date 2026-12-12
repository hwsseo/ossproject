"""기능 5 — 원격 플래그 설정 로더 (TTL 캐시 · 실패/오류 시 안전한 대체)."""
import json

import pytest

from server.features.config_loader import ConfigError, FlagConfigLoader, validate_config

GOOD_V1 = {"version": 1, "flags": {"self_care_tips": {"enabled": True, "rollout": 1}}}
GOOD_V2 = {"version": 2, "flags": {"self_care_tips": {"enabled": True, "rollout": 10}}}


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class FakeFetch:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = 0

    def __call__(self, url, timeout):
        self.calls += 1
        r = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        if isinstance(r, Exception):
            raise r
        return r if isinstance(r, str) else json.dumps(r)


@pytest.fixture
def local(tmp_path):
    p = tmp_path / "flags.json"
    p.write_text(json.dumps({"version": 0, "flags": {}}), encoding="utf-8")
    return p


def test_local_only_when_no_remote(local):
    loader = FlagConfigLoader(local)
    assert loader.get()["version"] == 0
    assert loader.source == "local"


def test_remote_is_used_when_available(local):
    loader = FlagConfigLoader(local, remote_url="https://x/flags.json", fetch=FakeFetch(GOOD_V1))
    assert loader.get()["version"] == 1
    assert loader.source == "remote"


def test_remote_is_cached_until_ttl_expires(local):
    clock, fetch = FakeClock(), FakeFetch(GOOD_V1, GOOD_V2)
    loader = FlagConfigLoader(local, remote_url="u", ttl=30, fetch=fetch, clock=clock)
    assert loader.get()["version"] == 1
    clock.t = 29
    assert loader.get()["version"] == 1 and fetch.calls == 1
    clock.t = 31
    assert loader.get()["version"] == 2 and fetch.calls == 2


def test_remote_failure_keeps_last_good_config(local):
    clock = FakeClock()
    fetch = FakeFetch(GOOD_V1, OSError("network down"))
    loader = FlagConfigLoader(local, remote_url="u", ttl=10, fetch=fetch, clock=clock)
    assert loader.get()["version"] == 1
    clock.t = 11
    assert loader.get()["version"] == 1
    assert loader.last_error and "network down" in loader.last_error


def test_remote_failure_on_first_load_falls_back_to_local(local):
    loader = FlagConfigLoader(local, remote_url="u", fetch=FakeFetch(OSError("boom")))
    assert loader.get()["version"] == 0
    assert loader.source == "local"


def test_invalid_remote_config_is_ignored(local):
    bad = {"version": 9, "flags": {"exp": {"type": "experiment", "variants": {"a": 70, "b": 70}}}}
    loader = FlagConfigLoader(local, remote_url="u", fetch=FakeFetch(bad))
    assert loader.get()["version"] == 0
    assert "variants" in loader.last_error or "100" in loader.last_error


def test_garbage_remote_body_is_ignored(local):
    loader = FlagConfigLoader(local, remote_url="u", fetch=FakeFetch("<html>not json"))
    assert loader.get()["version"] == 0


@pytest.mark.parametrize(
    "cfg",
    [
        [],
        {"flags": {}},
        {"version": "1", "flags": {}},
        {"version": 1, "flags": []},
        {"version": 1, "flags": {"f": {"rollout": 150}}},
    ],
)
def test_validate_config_rejects_bad_shapes(cfg):
    with pytest.raises(ConfigError):
        validate_config(cfg)


def test_repo_flags_json_is_valid():
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "config" / "flags.json"
    cfg = validate_config(json.loads(path.read_text(encoding="utf-8")))
    assert len(cfg["flags"]) >= 3  # 과제 요구: Feature Flag 3개 이상
    assert any(f.get("type") == "experiment" for f in cfg["flags"].values())


def test_cache_busted_url_adds_query():
    from server.features.config_loader import _cache_busted

    assert _cache_busted("https://x/flags.json").startswith("https://x/flags.json?_=")
    assert "&_=" in _cache_busted("https://x/flags.json?a=1")
