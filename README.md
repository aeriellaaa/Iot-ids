# Real-Time Intelligent IDS for Large-Scale IoT

UROP project. Akshata: edge pipeline (capture, features, online detector, response, benchmarks).
Aanchal: datasets, baseline, feature selection, federated learning, evaluation.

## Setup (VS Code)
```
python -m venv .venv
.venv\Scripts\activate        # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```
In VS Code: Ctrl+Shift+P -> "Python: Select Interpreter" -> pick `.venv`.

## Run
```
python -m src.pipeline.run          # synthetic traffic + SYN flood
python -m src.bench.throughput      # speed / memory
pytest                              # tests
```

## Contract between the two of us
- `configs/features.yaml` is the single feature schema. Bump `version` if you change it.
- Models follow `src/models/base.py` (`predict(x) -> (label, confidence)`).

## Detector (A4)
`src/models/kitnet.py` is a Kitsune-style ensemble of tiny autoencoders (numpy only). Switch with
`detector: kitnet | zscore` in `configs/pipeline.yaml` or `--detector zscore` on the command line.

## Constrained-device testing (A8, software only)
No hardware needed for a first pass:
```
python -m src.edge.emulate --profile rpi4 --target-pps 500
python -m src.edge.emulate --profile rpi_zero2w
python -m src.edge.emulate --profile esp32        # checks whether the model would fit in MCU RAM
python scripts/run_constrained.py rpi_zero2w      # same test under REAL Docker CPU/RAM limits (see below)
```
Profiles are in `src/edge/profiles.py`. `cpu_factor` is a rough estimate; replace it with a measured value
once you run `python -m src.bench.throughput` on a real Pi (that real number is what goes in the paper).
The ESP32 profile is a size/feasibility check only, since ESP32 cannot run Python + numpy.

## Response engine (A6)
`src/response/engine.py` escalates per source IP: alert -> rate_limit -> block (expires after `ttl_seconds`)
-> quarantine (until an operator calls `release`). Allowlisted IPs (gateway/servers) are never touched.
`src/response/nft.py` turns each action into `nft` commands. With `dry_run: true` (default) it only prints them.
Real enforcement (`dry_run: false`) needs Linux + root, acts on the `forward` chain (Pi used as a gateway),
and must only be tested inside a VM or network namespace first.

## Evaluation on labeled data
`python -m src.eval.evaluate data\sample_labeled.csv` scores the detector on a CSV/Parquet with the 7 feature
columns plus a `label` column (`benign` or attack name). `python scripts/make_sample_labeled.py` writes an example.
This is the hand-off format for Aanchal's processed datasets.

## Software-only device emulation
No hardware needed. See `docs/software_emulation.md`: estimate table (`python -m src.edge.report`), real CPU/RAM limits in Docker
(`python scripts/run_constrained.py rpi_zero2w`), and ARM64 emulation (`--arm`). Real-Pi instructions in
`docs/raspberry_pi_guide.md` are optional.
