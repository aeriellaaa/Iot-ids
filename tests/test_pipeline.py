from src.capture.replay import synthetic
from src.pipeline.run import run

def test_detects_flood_with_few_false_alarms():
    r = run(synthetic(seed=1), verbose=False)
    assert r["tp"] > 0, "attack never detected"
    assert r["fp"] <= 0.02 * r["windows"], "too many false alarms"
