"""A2: packet sources. Every source yields Packet objects in time order,
so the rest of the pipeline does not care whether traffic is live, a PCAP or synthetic."""
from dataclasses import dataclass
from typing import Iterator, Optional
import numpy as np

@dataclass
class Packet:
    ts: float
    src: str
    dst: str
    dport: int
    size: int
    syn: bool = False
    is_attack: Optional[bool] = None   # ground truth, only known for synthetic data

def read_pcap(path: str) -> Iterator[Packet]:
    """Replay a saved capture (e.g. a CICIoT2023 PCAP) as a stream."""
    from scapy.all import PcapReader, IP, TCP, UDP
    with PcapReader(path) as reader:
        for p in reader:
            if IP not in p:
                continue
            l4 = p[TCP] if TCP in p else (p[UDP] if UDP in p else None)
            yield Packet(
                ts=float(p.time), src=p[IP].src, dst=p[IP].dst,
                dport=int(l4.dport) if l4 is not None else 0,
                size=len(p), syn=bool(TCP in p and p[TCP].flags & 0x02),
            )

def live_capture(iface: str, count: int = 0) -> Iterator[Packet]:
    """Live sniffing (needs root/admin). Yields packets as they arrive."""
    import queue
    from scapy.all import sniff, IP, TCP, UDP
    q: "queue.Queue[Packet]" = queue.Queue()
    def cb(p):
        if IP in p:
            l4 = p[TCP] if TCP in p else (p[UDP] if UDP in p else None)
            q.put(Packet(float(p.time), p[IP].src, p[IP].dst,
                         int(l4.dport) if l4 is not None else 0, len(p),
                         bool(TCP in p and p[TCP].flags & 0x02)))
    import threading
    threading.Thread(target=lambda: sniff(iface=iface, prn=cb, store=False, count=count), daemon=True).start()
    while True:
        yield q.get()

def synthetic(duration=60.0, n_devices=10, attack_start=30.0, attack_end=45.0,
              attack_rate=400.0, seed=0) -> Iterator[Packet]:
    """Fake but realistic-enough traffic: quiet IoT devices plus one SYN-flood attacker."""
    rng = np.random.default_rng(seed)
    pkts = []
    for i in range(n_devices):
        src = f"10.0.0.{i + 1}"
        n = rng.poisson(5.0 * duration)
        for t in rng.uniform(0, duration, n):
            pkts.append(Packet(float(t), src, "10.0.1.1", int(rng.choice([80, 443, 1883])),
                               int(max(40, rng.normal(300, 50))), False, False))
    atk = "10.0.0.99"
    n = rng.poisson(attack_rate * (attack_end - attack_start))
    for t in rng.uniform(attack_start, attack_end, n):
        pkts.append(Packet(float(t), atk, "10.0.1.1", int(rng.integers(1, 65535)), 60, True, True))
    pkts.sort(key=lambda p: p.ts)
    yield from pkts
