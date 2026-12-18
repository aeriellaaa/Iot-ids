# Software-only testing of constrained devices (no hardware)

Three layers, from simplest to most realistic. All run on your PC.

1. **Estimate table** (no Docker): `python -m src.edge.report` scales your PC's measured speed by each profile's rough `cpu_factor`, checks RAM use and model size, and does an ESP32 size check. Quick, but the device rows are estimates.
2. **Enforced limits** (Docker Desktop): `python scripts/run_constrained.py rpi_zero2w` runs the benchmark in a container that is really limited to 0.5 CPU and 256 MB RAM. If it runs out of RAM it is killed, which is a genuine result. Run it again with `--cpus 0.2`, `0.1`, `0.05` to find how little CPU the IDS needs to keep up. That CPU demand is a real measurement.
3. **ARM64 emulation** (Docker Desktop): add `--arm` to run the same code as a real ARM64 program under QEMU. This shows the code works on a Pi's architecture and what memory it uses. Speed under QEMU is not representative of a real Pi, so only quote the memory and "it runs" result.

Then run `python -m src.edge.report` again: it adds a table of everything measured under limits to `docs/emulator_results.md`.

## What to write in the paper
- State clearly that devices were emulated in software (resource-limited containers and ARM64 emulation), not tested on hardware.
- Report measured numbers (CPU demand, RSS memory, model size) as measurements, and scaled device speeds as estimates.
- List real-hardware testing as future work.
