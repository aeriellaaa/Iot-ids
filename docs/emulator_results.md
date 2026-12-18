# Emulator results

Measured on: Intel64 Family 6 Model 154 Stepping 4, GenuineIntel (AMD64, 12 cores, 16832 MB RAM, Python 3.13.5), 2026-12-18.

Host measurement: 75,514 packets/s, window latency p50/p95 0.179/0.214 ms, process RSS 42 MB, model 48 params (0.09 KB as float16).

Device rows are ESTIMATES: host numbers scaled by each profile's `cpu_factor` (a rough guess until calibrated on real hardware). Target load: 500 packets/s.

| Profile | Est. packets/s | Est. p95 latency (ms) | RAM (MB) | Fits RAM (RSS <= 50%) | Keeps up |
|---|---|---|---|---|---|
| laptop | 75,514 | 0.21 | host | n/a | yes |
| rpi4 | 11,327 | 1.42 | 4096 | yes | yes |
| rpi_zero2w | 4,531 | 3.56 | 512 | yes | yes |

## Measured under enforced container limits (real measurements, no scaling)

| Profile | Limits | Architecture | Packets/s | p95 latency (ms) | RSS (MB) |
|---|---|---|---|---|---|
| rpi_zero2w | cpus=0.05,mem=256m | x86_64 | 1,289 | 96.562 | 45 |
| rpi_zero2w | cpus=0.1,mem=256m | x86_64 | 3,111 | 1.685 | 44 |
| rpi_zero2w | cpus=0.5,mem=256m | x86_64 | 31,100 | 0.578 | 45 |

Limits are enforced by Docker (CPU time share and RAM). Rows run through QEMU (arch=arm64) prove the code runs on ARM64 but their speed is not representative of a real Pi.

## ESP32-class feasibility (size check only, not a run)

Usable RAM budget 200 KB; weights must stay under 50% of it. Needs a C/MicroPython port.

| Weights format | Size (KB) | Fits |
|---|---|---|
| float32 | 0.19 | yes |
| float16 | 0.09 | yes |
| int8 | 0.05 | yes |
