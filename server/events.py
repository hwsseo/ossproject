import json
import re
from collections import Counter, deque
from datetime import datetime, timezone

ALLOWED = {"page_view", "check_submit", "exposure", "help_click", "tips_view", "tips_click",
           "checkin_submit"}


class EventValidationError(ValueError):
    pass


class EventStore:
    def __init__(self, path=None, assign=None, max_memory=5000):
        self.path = path
        self.assign = assign
        self.events = deque(maxlen=max_memory)

    def record(self, raw):
        uid = raw.get("user_id")
        if not uid or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", uid):
            raise EventValidationError("user_id")
        if raw.get("event") not in ALLOWED:
            raise EventValidationError("event")
        props = raw.get("props", {})
        if len(props) > 10:
            raise EventValidationError("props")
        for v in props.values():
            if not isinstance(v, (str, int, float, bool)) or (isinstance(v, str) and len(v) > 200):
                raise EventValidationError("props")
        exp = raw.get("experiment")
        if exp:
            if raw.get("variant") != self.assign(exp, uid):
                raise EventValidationError("variant")
        e = {"ts": datetime.now(timezone.utc).isoformat(), "user_id": uid, "event": raw["event"],
             "experiment": exp, "variant": raw.get("variant"), "props": props}
        self.events.append(e)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        return e

    def count(self):
        return len(self.events)

    def export(self):
        return list(self.events)

    def counts(self):
        return dict(Counter(e["event"] for e in self.events))

    def summary(self, experiment, exposure, conversion):
        exposed = {}
        converted = {}
        for e in self.events:
            if e["experiment"] != experiment:
                continue
            if e["event"] == exposure:
                exposed.setdefault(e["variant"], set()).add(e["user_id"])
        for e in self.events:
            if e["experiment"] == experiment and e["event"] == conversion:
                if e["user_id"] in exposed.get(e["variant"], set()):
                    converted.setdefault(e["variant"], set()).add(e["user_id"])
        out = {}
        for v, users in exposed.items():
            c = len(converted.get(v, set()))
            out[v] = {"exposed": len(users), "converted": c, "rate": c / len(users)}
        return out
