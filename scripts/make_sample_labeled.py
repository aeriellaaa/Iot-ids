"""python scripts/make_sample_labeled.py  -> data/sample_labeled.csv (the format Aanchal must deliver)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.eval.sample_data import synthetic_windows_df

out = Path(__file__).resolve().parents[1] / "data" / "sample_labeled.csv"
out.parent.mkdir(exist_ok=True)
df = synthetic_windows_df()
df.to_csv(out, index=False)
print(f"wrote {len(df)} rows ({(df.label != 'benign').sum()} attack) to {out}")
