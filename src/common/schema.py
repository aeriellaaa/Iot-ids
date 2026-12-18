from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]

def load_yaml(name: str) -> dict:
    with open(ROOT / "configs" / name) as f:
        return yaml.safe_load(f)

def feature_names() -> list[str]:
    return [f["name"] for f in load_yaml("features.yaml")["features"]]
