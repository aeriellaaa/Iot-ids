> **Optional.** Only for if you ever get real hardware. The project does not need it: see docs/software_emulation.md.

# Running the IDS on a real Raspberry Pi

Goal: get ONE real benchmark number from a Pi, so the paper uses measured data instead of the emulator's estimate.

## 1. Prepare the Pi
1. Flash Raspberry Pi OS Lite (64-bit) with Raspberry Pi Imager. In its settings set a hostname, username/password, Wi-Fi, and enable SSH.
2. Boot it, then from your PC: `ssh <user>@<hostname>.local`
3. On the Pi:
```
sudo apt update
sudo apt install -y git python3-venv
git clone https://github.com/aeriellaaa/iot-ids.git
cd iot-ids
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-edge.txt
```
(The repo is private, so git will ask for your GitHub username and a personal access token as the password. Or copy the folder over with `scp`.)

## 2. Benchmark
```
python -m src.bench.throughput --out results/pi.json
python -m src.edge.report --target-pps 500
```
Let the Pi sit idle and cool first; do not run anything else at the same time. Note the Pi model and whether it has a heatsink/fan.

## 3. Calibrate the emulator
Run on your PC: `python -m src.bench.throughput --out results/laptop.json`
Copy `results/pi.json` to your PC (`scp <user>@<hostname>.local:iot-ids/results/pi.json results/`), then:
```
python scripts/calibrate.py --ref results/laptop.json --device results/pi.json
```
Put the printed `cpu_factor` into the matching profile in `src/edge/profiles.py`.

## 4. Optional later: real nftables test
Only inside a VM or Linux network namespace, never on your main network. Needs `sudo apt install nftables` and
`dry_run: false` in `configs/pipeline.yaml`. Rules act on the `forward` chain, so the Pi must be routing traffic
(`sudo sysctl -w net.ipv4.ip_forward=1`).
