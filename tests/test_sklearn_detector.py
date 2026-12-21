import pytest
pytest.importorskip("sklearn")
import joblib
from sklearn.ensemble import RandomForestClassifier
from src.common.schema import feature_names, load_yaml
from src.eval.sample_data import synthetic_windows_df
from src.eval.evaluate import evaluate
from src.models.sklearn_detector import SklearnDetector

def _train(tmp_path, seed=0):
    df = synthetic_windows_df(seed=seed)
    m = RandomForestClassifier(n_estimators=20, random_state=0).fit(df[feature_names()], df["label"])
    p = tmp_path / "m.joblib"
    joblib.dump(m, p)
    return str(p)

def test_sklearn_model_plugs_into_evaluate(tmp_path):
    cfg = load_yaml("pipeline.yaml")
    cfg["sklearn"] = {"model_path": _train(tmp_path)}
    r = evaluate(synthetic_windows_df(seed=5), detector="sklearn", cfg=cfg)
    assert r["recall"] > 0.9 and r["false_positive_rate"] < 0.02
    assert "syn_flood" in r["per_attack_class"]

def test_label_mapping_and_confidence(tmp_path):
    d = SklearnDetector(_train(tmp_path))
    df = synthetic_windows_df(seed=6)
    lab, conf = d.predict(df[df.label == "benign"][feature_names()].iloc[0].to_numpy())
    assert lab == "normal" and 0 < conf <= 1
    lab, _ = d.predict(df[df.label == "syn_flood"][feature_names()].iloc[0].to_numpy())
    assert lab == "syn_flood"

def test_wrong_feature_count_gives_clear_error(tmp_path):
    from sklearn.tree import DecisionTreeClassifier
    m = DecisionTreeClassifier().fit([[0, 1], [1, 0]], ["benign", "x"])
    p = tmp_path / "bad.joblib"
    joblib.dump(m, p)
    with pytest.raises(ValueError, match="Retrain on the 7-feature"):
        SklearnDetector(str(p))
