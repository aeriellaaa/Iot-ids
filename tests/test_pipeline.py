from src.capture.replay import synthetic
from src.pipeline.run import run

def test_detects_flood_with_few_false_alarms():
    r = run(synthetic(seed=1), verbose=False)
    assert r["tp"] > 0, "attack never detected"
    assert r["fp"] <= 0.02 * r["windows"], "too many false alarms"


def test_pcap_replay_matches_synthetic(tmp_path):
    """Writes a PCAP with scapy, replays it, and checks the flood is still caught."""
    import pytest
    scapy = pytest.importorskip("scapy.all")
    from src.capture.replay import read_pcap
    p = tmp_path / "t.pcap"
    with scapy.PcapWriter(str(p), sync=True) as w:
        for pk in synthetic(seed=1):
            x = (scapy.Ether() / scapy.IP(src=pk.src, dst=pk.dst) /
                 scapy.TCP(dport=pk.dport, flags="S" if pk.syn else "PA") /
                 scapy.Raw(b"x" * max(0, pk.size - 54)))
            x.time = 1_700_000_000.0 + pk.ts
            w.write(x)
    pkts = list(read_pcap(str(p)))
    assert len(pkts) > 5000
    assert any(k.syn for k in pkts)
    r = run(iter(pkts), verbose=False)          # no ground truth in a PCAP, so check blocking instead
    assert r["dropped_packets"] > 0, "flood source was never blocked"
