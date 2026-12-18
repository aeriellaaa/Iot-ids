"""A6: response engine. Escalation ladder per source IP:
    alert  ->  rate_limit  ->  block (auto-expires)  ->  quarantine (until released)
A device that gets blocked again after its block expired is quarantined.
Safety: allowlisted IPs (gateway, servers) are never touched, only alerted."""
from collections import Counter
from .nft import NftBackend

LEVEL = {"none": 0, "alert": 1, "rate_limit": 2, "block": 3, "quarantine": 4}


class ResponseEngine:
    def __init__(self, block_conf=0.9, rate_limit_conf=0.7, dry_run=True, ttl_seconds=300,
                 quarantine_after=2, rate_limit_pps=100, allowlist=(), quarantine_host=None):
        self.block_conf, self.rate_limit_conf = block_conf, rate_limit_conf
        self.ttl, self.quarantine_after = ttl_seconds, quarantine_after
        self.allowlist = set(allowlist)
        self.backend = NftBackend(dry_run, rate_limit_pps, quarantine_host)
        self.active: dict[str, dict] = {}
        self.strikes = Counter()
        self.log: list[dict] = []
        self.backend.setup()

    @classmethod
    def from_config(cls, c: dict):
        return cls(c.get("block_conf", 0.9), c.get("rate_limit_conf", 0.7), c.get("dry_run", True),
                   c.get("ttl_seconds", 300), c.get("quarantine_after", 2), c.get("rate_limit_pps", 100),
                   c.get("allowlist", []), c.get("quarantine_host"))

    def decide(self, label: str, conf: float) -> str:
        if label == "normal":
            return "none"
        if conf >= self.block_conf:
            return "block"
        if conf >= self.rate_limit_conf:
            return "rate_limit"
        return "alert"

    def _expire(self, src: str, ts: float):
        e = self.active.get(src)
        if e and e["until"] is not None and ts >= e["until"]:
            self.backend.remove(e["action"], src)
            del self.active[src]
            self.log.append({"ts": ts, "src": src, "action": "expired"})

    def status(self, src: str, ts: float = None) -> str:
        if ts is not None:
            self._expire(src, ts)
        return self.active[src]["action"] if src in self.active else "none"

    def is_blocked(self, src: str, ts: float = None) -> bool:
        return self.status(src, ts) in ("block", "quarantine")

    def apply(self, src: str, action: str, ts: float) -> str:
        """Carry out `action` for src. Returns the action actually taken ('none' if nothing new)."""
        if action == "none":
            return "none"
        if src in self.allowlist:
            self.log.append({"ts": ts, "src": src, "action": "alert", "note": "allowlisted"})
            return "alert"
        cur = self.status(src, ts)
        if action == "alert":
            self.log.append({"ts": ts, "src": src, "action": "alert"})
            return "alert"
        if cur != "none" and LEVEL[action] <= LEVEL[cur]:
            return "none"                                   # already handled at this level or higher
        if action == "block" and self.strikes[src] + 1 >= self.quarantine_after:
            action = "quarantine"                           # repeat offender
        if cur != "none":
            self.backend.remove(cur, src)                   # replace the lower-level rule
        ttl = None if action == "quarantine" else self.ttl
        self.backend.add(action, src, ttl)
        self.active[src] = {"action": action, "until": None if ttl is None else ts + ttl}
        if action in ("block", "quarantine"):
            self.strikes[src] += 1
        self.log.append({"ts": ts, "src": src, "action": action})
        return action

    def release(self, src: str, ts: float = 0.0):
        """Manually free a quarantined/blocked device (operator decision)."""
        e = self.active.pop(src, None)
        if e:
            self.backend.remove(e["action"], src)
            self.log.append({"ts": ts, "src": src, "action": "released"})

    def teardown(self):
        self.backend.teardown()
