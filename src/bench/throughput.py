"""A7 (starter): packets/sec, latency and peak memory of the pipeline on this machine.
Run on the laptop first, then again on the Raspberry Pi to compare."""
import time, tracemalloc, psutil, os
from src.capture.replay import synthetic
from src.pipeline.run import run

if __name__ == "__main__":
    pkts = list(synthetic())            # pre-generate so we time only the pipeline
    tracemalloc.start()
    t = time.perf_counter()
    res = run(iter(pkts), verbose=False)
    dt = time.perf_counter() - t
    _, peak = tracemalloc.get_traced_memory()
    print(f"packets: {len(pkts)}  time: {dt:.2f}s  throughput: {len(pkts)/dt:,.0f} pkt/s")
    print(f"window latency p50/p95: {res['latency_ms_p50']:.3f} / {res['latency_ms_p95']:.3f} ms")
    print(f"peak Python memory: {peak/1e6:.1f} MB   process RSS: {psutil.Process(os.getpid()).memory_info().rss/1e6:.0f} MB")
