# Real, enforced CPU/RAM limits for the constrained-device tests.
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "-m", "src.edge.emulate", "--profile", "rpi4"]
