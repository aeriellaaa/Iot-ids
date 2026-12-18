import numpy as np
from src.capture.replay import synthetic
from src.pipeline.run import run
from src.models.kitnet import KitNET, group_features

def test_kitnet_detects_flood_few_false_alarms():
    r = run(synthetic(seed=1), verbose=False, detector="kitnet")
    assert r["tp"] > 0 and r["fn"] == 0
    assert r["fp"] <= 0.02 * r["windows"]

def test_kitnet_learns_normal_then_flags_outlier():
    rng = np.random.default_rng(0)
    m = KitNET(7, fm_grace=30, ad_grace=150, threshold=15)
    for _ in range(400):
        m.predict(np.abs(rng.normal([5, 300, 40, .2, 1, 3, 0], [1, 30, 5, .05, 0.1, .5, 0.01])))
    label, _ = m.predict(np.array([500, 60, 0, .002, 1, 900, 1.0]))
    assert label == "anomaly"

def test_grouping_covers_all_features_once():
    X = np.random.default_rng(0).normal(size=(50, 7))
    g = group_features(X, 3)
    assert sorted(i for grp in g for i in grp) == list(range(7))

def test_model_is_tiny():
    m = KitNET(7); 
    for _ in range(200): m.predict(np.random.default_rng(1).random(7) + 1)
    assert m.size_bytes(16) < 10_000
