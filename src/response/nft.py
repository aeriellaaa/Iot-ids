"""nftables backend. Builds the exact `nft` commands for each response and (only when
dry_run=False, on Linux, as root) runs them. In dry_run it just records them so you can
show/inspect them. Commands run WITHOUT a shell, and every IP is validated first, so a
malicious packet field can never inject a command.
Works on a gateway (Pi acting as router/AP): rules hook the `forward` chain."""
import ipaddress, os, platform, shlex, subprocess

TABLE = "iot_ids"
SETS = {"rate_limit": "limited", "block": "blocked", "quarantine": "quarantined"}


def valid_ipv4(ip: str) -> str:
    a = ipaddress.ip_address(ip)          # raises ValueError on anything that is not an IP
    if a.version != 4:
        raise ValueError(f"IPv4 only for now: {ip}")
    return str(a)


class NftBackend:
    def __init__(self, dry_run=True, rate_limit_pps=100, quarantine_host=None):
        self.dry_run = dry_run
        self.rate_limit_pps = int(rate_limit_pps)
        self.quarantine_host = valid_ipv4(quarantine_host) if quarantine_host else None
        self.commands: list[str] = []

    def _run(self, cmd: str, check=True):
        self.commands.append(cmd)
        if not self.dry_run:
            subprocess.run(shlex.split(cmd), check=check)

    def _guard(self):
        if not self.dry_run and (platform.system() != "Linux" or os.geteuid() != 0):
            raise RuntimeError("Real nftables needs Linux and root. Use dry_run: true elsewhere.")

    def setup(self):
        self._guard()
        t = f"inet {TABLE}"
        cmds = [
            f"nft add table {t}",
            f"nft add set {t} blocked {{ type ipv4_addr; flags timeout; }}",
            f"nft add set {t} limited {{ type ipv4_addr; flags timeout; }}",
            f"nft add set {t} quarantined {{ type ipv4_addr; }}",
            f"nft add chain {t} forward {{ type filter hook forward priority 0; policy accept; }}",
        ]
        if self.quarantine_host:   # quarantined devices may still reach the remediation server
            cmds.append(f"nft add rule {t} forward ip saddr @quarantined ip daddr {self.quarantine_host} accept")
        cmds += [
            f"nft add rule {t} forward ip saddr @blocked drop",
            f"nft add rule {t} forward ip saddr @quarantined drop",
            f"nft add rule {t} forward ip saddr @limited limit rate over {self.rate_limit_pps}/second drop",
        ]
        for c in cmds:
            self._run(c)

    def add(self, action: str, ip: str, ttl=None):
        ip, s = valid_ipv4(ip), SETS[action]
        elem = f"{ip} timeout {int(ttl)}s" if ttl else ip
        self._run(f"nft add element inet {TABLE} {s} {{ {elem} }}")

    def remove(self, action: str, ip: str):
        self._run(f"nft delete element inet {TABLE} {SETS[action]} {{ {valid_ipv4(ip)} }}", check=False)

    def teardown(self):
        self._run(f"nft delete table inet {TABLE}", check=False)
