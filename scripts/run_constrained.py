"""Run the benchmark inside Docker with REAL, enforced CPU and RAM limits. No hardware needed.
Needs Docker Desktop (free for students/personal use). Results go to results/docker_*.json.
  python scripts/run_constrained.py rpi_zero2w                 # profile limits (0.5 CPU, 256 MB)
  python scripts/run_constrained.py rpi4 --arm                 # run as a real ARM64 binary under QEMU emulation
  python scripts/run_constrained.py rpi_zero2w --cpus 0.05     # how much CPU does the IDS need? try smaller and smaller
  python scripts/run_constrained.py rpi4 --dry-run             # just print the docker commands
Then:  python -m src.edge.report   (adds a 'measured under limits' table)
Notes: --cpus limits CPU TIME as a share of one host core, not the Pi's slower clock, so it shows how much
CPU the IDS needs. --arm proves the code runs on ARM64 and shows memory use, but QEMU speed is NOT
representative of a real Pi, so do not quote its packets/s as Pi speed."""
import argparse, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.edge.profiles import PROFILES

ap = argparse.ArgumentParser()
ap.add_argument("profile", nargs="?", default="rpi_zero2w", choices=PROFILES)
ap.add_argument("--cpus", type=float, help="override the profile's CPU limit")
ap.add_argument("--mem", help="override the profile's RAM limit, e.g. 128m")
ap.add_argument("--arm", action="store_true", help="run as linux/arm64 through QEMU emulation")
ap.add_argument("--dry-run", action="store_true")
a = ap.parse_args()

p = PROFILES[a.profile]
if not p.get("docker_cpus"):
    sys.exit(f"{a.profile} has no container limits (ESP32 is a size check only).")
cpus, mem = a.cpus or p["docker_cpus"], a.mem or p["docker_mem"]
plat = ["--platform", "linux/arm64"] if a.arm else []
tag = "iot-ids-arm" if a.arm else "iot-ids-native"
suffix = f"{a.profile}_{cpus}cpu_{mem}" + ("_arm" if a.arm else "")
limits = f"cpus={cpus},mem={mem}" + (",arch=arm64-via-QEMU" if a.arm else "")

build = ["docker", "build", *plat, "-t", tag, "-f", "docker/Dockerfile", "."]
run = ["docker", "run", "--rm", *plat, f"--cpus={cpus}", f"--memory={mem}", f"--memory-swap={mem}",
       "-e", f"IDS_PROFILE={a.profile}", "-e", f"IDS_LIMITS={limits}",
       "-v", f"{ROOT / 'results'}:/app/results", tag,
       "python", "-m", "src.bench.throughput", "--runs", "1" if a.arm else "3",
       "--out", f"results/docker_{suffix}.json"]
for cmd in (build, run):
    print("$", " ".join(cmd))
    if not a.dry_run:
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            sys.exit(f"Command failed. Is Docker Desktop running? (exit code {r.returncode})")
