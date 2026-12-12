"""A/B 실험 변형(variant) 할당.

실험도 하나의 플래그(type=experiment)로 정의한다. 먼저 플래그 평가로 "실험 대상인지"를 정하고,
대상이면 가중치(variants)에 따라 변형을 고른다.

- **할당 일관성**: 변형은 ``bucket("{실험}:variant", user)`` 로만 정해지므로 같은 사용자는
  기기·시점·서버/웹 어디서 계산해도 같은 변형을 받는다 (저장소 없이도 일관성 보장).
- **독립성**: 대상 여부(rollout)와 변형 선택에 서로 다른 salt 를 써서,
  rollout 을 50% 로 줄여도 대상 안에서 control/treatment 비율이 유지된다.
- **우선순위**: 환경 변수 강제(kill switch) > QA 강제 변형(force_variants) > 일반 할당
"""
from dataclasses import dataclass
from typing import Mapping, Optional

from server.features.evaluator import Context, evaluate
from server.features.hashing import BUCKETS, bucket

VARIANT_SALT_SUFFIX = ":variant"


@dataclass(frozen=True)
class Assignment:
    variant: Optional[str]
    reason: str


def validate_variants(variants: Mapping[str, float]) -> None:
    """변형이 2개 이상이고, 비율이 0 이상이며, 합이 100인지 확인한다."""
    if len(variants) < 2:
        raise ValueError("실험에는 변형이 2개 이상 필요합니다")
    if any(weight < 0 for weight in variants.values()):
        raise ValueError("변형 비율은 0 이상이어야 합니다")
    if abs(sum(variants.values()) - 100) > 1e-9:
        raise ValueError(f"변형 비율의 합이 100이 아닙니다: {sum(variants.values())}")


def _pick_variant(name: str, variants: Mapping[str, float], user_id: str) -> str:
    """누적 비율 구간에서 사용자 버킷이 속한 변형을 고른다."""
    position = bucket(name + VARIANT_SALT_SUFFIX, user_id)
    upper = 0.0
    for variant, weight in variants.items():
        upper += weight * BUCKETS / 100
        if position < upper:
            return variant
    return next(reversed(list(variants)))  # 부동소수 오차 대비


def assign(
    name: str,
    exp: Mapping,
    ctx: Context,
    overrides: Optional[Mapping[str, bool]] = None,
) -> Assignment:
    """실험 ``name`` 에서 사용자에게 변형을 할당한다. 실험 대상이 아니면 variant=None."""
    if overrides and name in overrides and not overrides[name]:
        return Assignment(None, "override")
    forced = exp.get("force_variants", {})
    if ctx.user_id in forced:
        return Assignment(forced[ctx.user_id], "forced")
    decision = evaluate(name, exp, ctx, overrides)
    if not decision.enabled:
        return Assignment(None, decision.reason)
    variants = exp.get("variants", {})
    validate_variants(variants)
    return Assignment(_pick_variant(name, variants, ctx.user_id), "bucketed")
