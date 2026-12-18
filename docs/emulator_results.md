# Emulator results

Measured on: Intel64 Family 6 Model 154 Stepping 4, GenuineIntel (AMD64, 12 cores, 16832 MB RAM, Python 3.13.5), 2026-12-18.

Host measurement: 77,910 packets/s, window latency p50/p95 0.174/0.199 ms, process RSS 42 MB, model 48 params (0.09 KB as float16).

Device rows are ESTIMATES: host numbers scaled by each profile's `cpu_factor` (a rough guess until calibrated on real hardware). Target load: 500 packets/s.

| Profile | Est. packets/s | Est. p95 latency (ms) | RAM (MB) | Fits RAM (RSS <= 50%) | Keeps up |
|---|---|---|---|---|---|
| laptop | 77,910 | 0.20 | host | n/a | yes |
| rpi4 | 11,686 | 1.33 | 4096 | yes | yes |
| rpi_zero2w | 4,675 | 3.32 | 512 | yes | yes |

## ESP32-class feasibility (size check only, not a run)

Usable RAM budget 200 KB; weights must stay under 50% of it. Needs a C/MicroPython port.

| Weights format | Size (KB) | Fits |
|---|---|---|
| float32 | 0.19 | yes |
| float16 | 0.09 | yes |
| int8 | 0.05 | yes |
