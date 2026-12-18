"""Build the image and run the emulator under real Docker limits for a profile.
python scripts/run_constrained.py rpi_zero2w"""
import subprocess, sys
from src.edge.profiles import docker_cmd

name = sys.argv[1] if len(sys.argv) > 1 else "rpi_zero2w"
cmd = docker_cmd(name)
if not cmd:
    sys.exit(f"{name} has no Docker limits (use the emulator directly).")
subprocess.run(["docker", "build", "-t", "iot-ids", "-f", "docker/Dockerfile", "."], check=True)
print("Running:", cmd)
subprocess.run(cmd, shell=True)
