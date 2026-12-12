"""Feature Flag · A/B 실험 · Canary 를 위한 모듈 묶음.

- hashing       : 결정적 해시 버킷팅 (서버·웹 공용 알고리즘)
- evaluator     : 플래그 평가 (환경 변수 / 대상 사용자·그룹 / 비율 롤아웃)
- experiments   : A/B 변형 할당
- config_loader : 원격 설정(TTL 캐시, 실패 시 안전 대체)
- canary        : Canary 헬스 게이트 판정
- FeatureService: 위 기능을 API 에서 쓰기 쉽게 묶은 진입점
"""
import os
from typing import Dict, Iterable, Mapping, Optional

from server.features.config_loader import FlagConfigLoader
from server.features.evaluator import Context, evaluate, overrides_from_env
from server.features.experiments import assign

SERVER_USER = "__server__"  # 서버 전체에 적용되는 ops 플래그 평가용 가상 사용자


class FeatureService:
    def __init__(
        self,
        loader: FlagConfigLoader,
        env: str = "production",
        environ: Optional[Mapping[str, str]] = None,
    ):
        self.loader = loader
        self.env = env
        self._environ = environ if environ is not None else os.environ

    @property
    def overrides(self) -> Dict[str, bool]:
        return overrides_from_env(self._environ)

    def _ctx(self, user_id: str, groups: Iterable[str] = ()) -> Context:
        return Context(user_id=user_id, groups=tuple(groups), env=self.env)

    def snapshot(self, user_id: str, groups: Iterable[str] = ()) -> Dict:
        """사용자 한 명 기준 모든 플래그·실험 결과 (웹이 /flags 로 받아 간다)."""
        cfg = self.loader.get()
        ctx = self._ctx(user_id, groups)
        flags, experiments, reasons = {}, {}, {}
        for name, flag in cfg["flags"].items():
            if flag.get("type") == "experiment":
                a = assign(name, flag, ctx, self.overrides)
                experiments[name] = a.variant
                flags[name] = a.variant is not None
                reasons[name] = a.reason
            else:
                d = evaluate(name, flag, ctx, self.overrides)
                flags[name] = d.enabled
                reasons[name] = d.reason
        return {
            "user_id": user_id,
            "env": self.env,
            "config_version": cfg["version"],
            "config_source": self.loader.source,
            "flags": flags,
            "experiments": experiments,
            "reasons": reasons,
        }

    def variant_of(self, experiment: str, user_id: str) -> Optional[str]:
        flag = self.loader.get()["flags"].get(experiment)
        if not flag or flag.get("type") != "experiment":
            return None
        return assign(experiment, flag, self._ctx(user_id), self.overrides).variant

    def server_flag(self, name: str) -> bool:
        """서버 전체에 적용되는 ops 플래그 (예: chaos_health_fail)."""
        flag = self.loader.get()["flags"].get(name)
        if flag is None:
            return False
        return evaluate(name, flag, self._ctx(SERVER_USER), self.overrides).enabled

    def experiment_metrics(self, experiment: str) -> Optional[Dict[str, str]]:
        flag = self.loader.get()["flags"].get(experiment)
        if not flag or flag.get("type") != "experiment":
            return None
        return flag.get("metrics", {"exposure": "exposure", "conversion": "help_click"})
