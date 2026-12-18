"""Write a small realistic PCAP (quiet IoT devices + a SYN flood) so the PCAP replay path
can be tested without downloading a big dataset.
Run:  python scripts/make_test_pcap.py          -> data/test.pcap
Then: python -m src.pipeline.run --pcap data/test.pcap"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scapy.all import IP, TCP, Raw, Ether, PcapWriter
from src.capture.replay import synthetic

out = Path(__file__).resolve().parents[1] / "data" / "test.pcap"
out.parent.mkdir(exist_ok=True)
T0 = 1_700_000_000.0
n = 0
with PcapWriter(str(out), sync=True) as w:
    for p in synthetic(seed=0):
        pkt = (Ether() / IP(src=p.src, dst=p.dst) /
               TCP(dport=p.dport, flags="S" if p.syn else "PA") /
               Raw(b"x" * max(0, p.size - 54)))
        pkt.time = T0 + p.ts
        w.write(pkt)
        n += 1
print(f"wrote {n} packets to {out}")
