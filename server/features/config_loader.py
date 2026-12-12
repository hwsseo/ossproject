import json
import time
import urllib.request

from server.features.experiments import validate_variants


class ConfigError(ValueError):
    pass


def validate_config(cfg):
    if not isinstance(cfg, dict):
        raise ConfigError("not object")
    if not isinstance(cfg.get("version"), int):
        raise ConfigError("version")
    if not isinstance(cfg.get("flags"), dict):
        raise ConfigError("flags")
    for name, f in cfg["flags"].items():
        r = f.get("rollout", 0)
        if not 0 <= r <= 100:
            raise ConfigError(f"{name} rollout")
        if f.get("type") == "experiment":
            try:
                validate_variants(f.get("variants", {}))
            except ValueError as e:
                raise ConfigError(f"{name} variants: {e}")
    return cfg


def _default_fetch(url, timeout):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read().decode("utf-8")


class FlagConfigLoader:
    def __init__(self, local_path, remote_url=None, ttl=30, fetch=None, clock=time.monotonic):
        self.local_path = local_path
        self.remote_url = remote_url
        self.ttl = ttl
        self.fetch = fetch or _default_fetch
        self.clock = clock
        self.cfg = None
        self.source = None
        self.loaded_at = None
        self.last_error = None

    def get(self):
        now = self.clock()
        if self.cfg is not None and self.loaded_at is not None and now - self.loaded_at < self.ttl:
            return self.cfg
        if self.remote_url:
            try:
                cfg = validate_config(json.loads(self.fetch(self.remote_url, 3)))
                self.cfg, self.source, self.loaded_at = cfg, "remote", now
                return cfg
            except Exception as e:
                self.last_error = str(e)
                self.loaded_at = now
        if self.cfg is None:
            with open(self.local_path, encoding="utf-8") as f:
                self.cfg = validate_config(json.load(f))
            self.source = "local"
            self.loaded_at = now
        return self.cfg
