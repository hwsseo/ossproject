"""플래그 설정 로더 — 원격(remote config) 우선, 실패해도 안전하게.

서버를 다시 배포하지 않고 플래그를 바꾸기 위해, 설정을 원격 URL(GitHub Pages 의 flags.json)에서
주기적으로 다시 읽는다. Canary 롤아웃은 이 파일의 rollout 값만 바꿔서 1→10→50→100% 로 확대한다.

안전 장치
- **TTL 캐시**: ``ttl`` 초 안에는 다시 받지 않는다 (요청마다 네트워크 호출 X)
- **실패 시 유지**: 원격이 죽거나 느리면 마지막으로 성공한 설정을 계속 쓴다
- **검증 후 반영**: 형식이 틀리거나(비율 합 ≠ 100 등) JSON 이 아니면 반영하지 않는다
- **첫 로드 실패**: 저장소에 포함된 로컬 파일(config/flags.json)로 시작한다
"""
import json
import time
import urllib.request
from pathlib import Path
from typing import Callable, Dict, Optional, Union

from server.features.experiments import validate_variants

FetchFn = Callable[[str, float], str]
FETCH_TIMEOUT = 3.0


class ConfigError(ValueError):
    """플래그 설정 형식 오류."""


def validate_config(cfg: object) -> Dict:
    """설정 구조를 검사하고, 문제가 없으면 그대로 돌려준다."""
    if not isinstance(cfg, dict):
        raise ConfigError("설정은 JSON 객체여야 합니다")
    if not isinstance(cfg.get("version"), int):
        raise ConfigError("version 은 정수여야 합니다")
    flags = cfg.get("flags")
    if not isinstance(flags, dict):
        raise ConfigError("flags 는 객체여야 합니다")
    for name, flag in flags.items():
        if not isinstance(flag, dict):
            raise ConfigError(f"{name}: 플래그 정의는 객체여야 합니다")
        rollout = flag.get("rollout", 0)
        if not isinstance(rollout, (int, float)) or not 0 <= rollout <= 100:
            raise ConfigError(f"{name}: rollout 은 0~100 이어야 합니다")
        if flag.get("type") == "experiment":
            try:
                validate_variants(flag.get("variants", {}))
            except ValueError as exc:
                raise ConfigError(f"{name}: variants 오류 — {exc}") from exc
    return cfg


def _cache_busted(url: str) -> str:
    """GitHub Pages CDN 은 최대 10분 캐시하므로 쿼리를 붙여 항상 최신 파일을 받는다."""
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}_={int(time.time())}"


def _http_fetch(url: str, timeout: float) -> str:
    headers = {"User-Agent": "maeumi-api", "Cache-Control": "no-cache"}
    req = urllib.request.Request(_cache_busted(url), headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as res:  # noqa: S310 - 설정된 URL 만 호출
        return res.read().decode("utf-8")


class FlagConfigLoader:
    def __init__(
        self,
        local_path: Union[str, Path],
        remote_url: Optional[str] = None,
        ttl: float = 30,
        fetch: Optional[FetchFn] = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.local_path = Path(local_path)
        self.remote_url = remote_url
        self.ttl = ttl
        self._fetch = fetch or _http_fetch
        self._clock = clock
        self._config: Optional[Dict] = None
        self._checked_at: Optional[float] = None
        self.source: Optional[str] = None
        self.last_error: Optional[str] = None

    def _fresh(self, now: float) -> bool:
        return self._config is not None and self._checked_at is not None and (
            now - self._checked_at < self.ttl
        )

    def _load_remote(self) -> Optional[Dict]:
        try:
            return validate_config(json.loads(self._fetch(self.remote_url, FETCH_TIMEOUT)))
        except Exception as exc:  # noqa: BLE001 - 어떤 실패든 이전 설정 유지
            self.last_error = f"{type(exc).__name__}: {exc}"
            return None

    def _load_local(self) -> Dict:
        return validate_config(json.loads(self.local_path.read_text(encoding="utf-8")))

    def get(self) -> Dict:
        """현재 적용할 설정. TTL 이 지났으면 원격을 다시 확인한다."""
        now = self._clock()
        if self._fresh(now):
            return self._config
        self._checked_at = now  # 실패해도 TTL 동안은 재시도하지 않음 (원격 장애 시 폭주 방지)
        remote = self._load_remote() if self.remote_url else None
        if remote is not None:
            self._config, self.source = remote, "remote"
        elif self._config is None:
            self._config, self.source = self._load_local(), "local"
        return self._config

    @property
    def version(self) -> Optional[int]:
        return self._config["version"] if self._config else None
