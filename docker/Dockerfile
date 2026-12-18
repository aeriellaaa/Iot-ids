# Container used for software-only constrained-device tests (real CPU/RAM limits, optional ARM via QEMU).
FROM python:3.11-slim
WORKDIR /app
COPY requirements-edge.txt .
RUN pip install --no-cache-dir -r requirements-edge.txt
COPY . .
CMD ["python", "-m", "src.bench.throughput"]
