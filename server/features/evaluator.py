"""Feature Flag 평가 엔진.

한 플래그가 특정 사용자에게 켜지는지 다음 우선순위로 판단한다 (먼저 걸리는 규칙이 이긴다).

1. **환경 변수 강제** ``FF_<플래그>=on|off`` — 운영 중 긴급 차단(kill switch)·강제 활성화
2. **enabled=false** — 플래그 자체가 꺼져 있음
3. **배포 환경(envs)** — production / preview / local 중 허용된 곳에서만
4. **대상 사용자(allow_users) · 그룹(allow_groups)** — 지정 대상은 비율과 상관없이 켬
5. **비율 롤아웃(rollout, 0~100%)** — 해시 버킷이 기준선 아래인 사용자만 켬.
   비율을 올려도 기존 사용자는 그대로 포함되므로 Canary 1→10→50→100% 확대에 쓴다.

결과에는 어떤 규칙으로 결정됐는지(reason)를 함께 남겨 디버깅·실험 로그에 쓴다.
"""
from dataclasses import dataclass
from typing import Mapping, Optional, Tuple

from server.features.hashing import BUCKETS, bucket

DEFAULT_ENVS = ("production", "preview", "local")
_TRUE = {"on", "true", "1", "yes"}
_FALSE = {"off", "false", "0", "no"}
ENV_PREFIX = "FF_"


@dataclass(frozen=True)
class Context:
    """평가 대상 사용자와 실행 환경."""

    user_id: str
    groups: Tuple[str, ...] = ()
    env: str = "production"


@dataclass(frozen=True)
class Decision:
    enabled: bool
    reason: str


def _rollout_threshold(percent: float) -> int:
    """0~100% 를 버킷 기준선(0~BUCKETS)으로 바꾼다. 범위를 벗어나면 잘라낸다."""
    percent = max(0.0, min(100.0, float(percent)))
    return int(round(percent * BUCKETS / 100))


def evaluate(
    name: str,
    flag: Mapping,
    ctx: Context,
    overrides: Optional[Mapping[str, bool]] = None,
) -> Decision:
    """플래그 하나를 평가한다. ``flag`` 는 config/flags.json 의 항목 하나."""
    if overrides and name in overrides:
        return Decision(bool(overrides[name]), "override")
    if not flag.get("enabled", False):
        return Decision(False, "disabled")
    if ctx.env not in flag.get("envs", DEFAULT_ENVS):
        return Decision(False, "env_excluded")
    if ctx.user_id in flag.get("allow_users", ()):
        return Decision(True, "target_user")
    if set(ctx.groups) & set(flag.get("allow_groups", ())):
        return Decision(True, "target_group")
    if bucket(name, ctx.user_id) < _rollout_threshold(flag.get("rollout", 0)):
        return Decision(True, "rollout")
    return Decision(False, "rollout_excluded")


def overrides_from_env(environ: Mapping[str, str]) -> dict:
    """``FF_SELF_CARE_TIPS=off`` 같은 환경 변수를 ``{"self_care_tips": False}`` 로 바꾼다.

    on/off 로 해석할 수 없는 값은 무시한다 (오타로 플래그가 엉뚱하게 바뀌지 않도록).
    """
    result = {}
    for key, raw in environ.items():
        if not key.startswith(ENV_PREFIX):
            continue
        value = raw.strip().lower()
        name = key[len(ENV_PREFIX) :].lower()
        if value in _TRUE:
            result[name] = True
        elif value in _FALSE:
            result[name] = False
    return result
