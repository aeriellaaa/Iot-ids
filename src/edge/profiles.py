"""Software models of constrained IoT hardware. Numbers are public-spec ballparks.
cpu_factor = rough speed of Python/numpy relative to a modern laptop core. It is an
ESTIMATE: calibrate it by running src.bench.throughput once on your real Pi."""

PROFILES = {
    "laptop":      dict(desc="Dev machine (no limits)", ram_mb=None, cpu_factor=1.0,
                        docker_cpus=None, docker_mem=None),
    "rpi4":        dict(desc="Raspberry Pi 4 (4 GB, Cortex-A72)", ram_mb=4096, cpu_factor=0.15,
                        docker_cpus=2.0, docker_mem="1g"),
    "rpi_zero2w":  dict(desc="Raspberry Pi Zero 2 W (512 MB, Cortex-A53)", ram_mb=512, cpu_factor=0.06,
                        docker_cpus=0.5, docker_mem="256m"),
    # ESP32 cannot run Python+numpy: judged by whether a C/MicroPython port of the model fits.
    "esp32":       dict(desc="ESP32-class MCU (520 KB SRAM, 240 MHz)", ram_mb=None, cpu_factor=None,
                        sram_kb=520, usable_kb=200, flash_kb=4096),
}

def docker_cmd(name, image="iot-ids", extra="python -m src.edge.emulate --profile {p} --no-limits"):
    p = PROFILES[name]
    if not p.get("docker_cpus"):
        return None
    return (f"docker run --rm --cpus={p['docker_cpus']} --memory={p['docker_mem']} "
            f"--memory-swap={p['docker_mem']} {image} " + extra.format(p=name))
