from dataclasses import dataclass

from server.features.hashing import bucket


@dataclass(frozen=True)
class Context:
    user_id: str
    groups: tuple = ()
    env: str = "production"


@dataclass(frozen=True)
class Decision:
    enabled: bool
    reason: str


def evaluate(name, flag, ctx, overrides=None):
    if overrides and name in overrides:
        return Decision(overrides[name], "override")
    if not flag.get("enabled", False):
        return Decision(False, "disabled")
    if ctx.env not in flag.get("envs", ["production", "preview", "local"]):
        return Decision(False, "env_excluded")
    if ctx.user_id in flag.get("allow_users", []):
        return Decision(True, "target_user")
    if set(ctx.groups) & set(flag.get("allow_groups", [])):
        return Decision(True, "target_group")
    if bucket(name, ctx.user_id) < flag.get("rollout", 0) * 100:
        return Decision(True, "rollout")
    return Decision(False, "rollout_excluded")


def overrides_from_env(environ):
    result = {}
    for k, v in environ.items():
        if k.startswith("FF_"):
            if v.lower() in ("on", "true", "1"):
                result[k[3:].lower()] = True
            elif v.lower() in ("off", "false", "0"):
                result[k[3:].lower()] = False
    return result
