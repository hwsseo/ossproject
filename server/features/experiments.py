from dataclasses import dataclass

from server.features.evaluator import evaluate
from server.features.hashing import bucket


@dataclass(frozen=True)
class Assignment:
    variant: object
    reason: str


def validate_variants(variants):
    if len(variants) < 2:
        raise ValueError("variants 2개 이상 필요")
    if any(w < 0 for w in variants.values()):
        raise ValueError("음수 비율")
    if sum(variants.values()) != 100:
        raise ValueError("합이 100이 아님")


def assign(name, exp, ctx, overrides=None):
    forced = exp.get("force_variants", {})
    if ctx.user_id in forced:
        return Assignment(forced[ctx.user_id], "forced")
    d = evaluate(name, exp, ctx, overrides)
    if not d.enabled:
        return Assignment(None, d.reason)
    variants = exp["variants"]
    validate_variants(variants)
    b = bucket(name + ":variant", ctx.user_id)
    acc = 0
    for v, w in variants.items():
        acc += w * 100
        if b < acc:
            return Assignment(v, "bucketed")
    return Assignment(list(variants)[-1], "bucketed")
