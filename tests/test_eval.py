import pytest
from src.eval.sample_data import synthetic_windows_df
from src.eval.evaluate import evaluate
from src.eval.metrics import binary_metrics

def test_metrics_math():
    m = binary_metrics([1, 1, 0, 0], [1, 0, 0, 1])
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (1, 1, 1, 1) and m["f1"] == 0.5

def test_evaluate_on_synthetic_table():
    r = evaluate(synthetic_windows_df(seed=2))
    assert r["recall"] >= 0.9 and r["false_positive_rate"] <= 0.02
    assert "syn_flood" in r["per_attack_class"]

def test_missing_columns_give_clear_error():
    df = synthetic_windows_df().drop(columns=["syn_ratio"])
    with pytest.raises(ValueError, match="missing columns"):
        evaluate(df)
