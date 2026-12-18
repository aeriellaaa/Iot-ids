"""A6 (starter): response actions. dry_run only records what it WOULD do.
Real enforcement (nftables/iptables) should be added behind dry_run=False and
only ever tested inside a VM or network namespace."""
from dataclasses import dataclass, field

@dataclass
class ResponseEngine:
    block_conf: float = 0.9
    rate_limit_conf: float = 0.7
    dry_run: bool = True
    blocked: set = field(default_factory=set)
    limited: set = field(default_factory=set)
    log: list = field(default_factory=list)

    def decide(self, label: str, conf: float) -> str:
        if label == "normal":
            return "none"
        if conf >= self.block_conf:
            return "block"
        if conf >= self.rate_limit_conf:
            return "rate_limit"
        return "alert"

    def apply(self, src: str, action: str, ts: float) -> None:
        if action == "none":
            return
        if action == "block":
            self.blocked.add(src)
        elif action == "rate_limit":
            self.limited.add(src)
        self.log.append({"ts": ts, "src": src, "action": action})

    def is_blocked(self, src: str) -> bool:
        return src in self.blocked
