import pandas as pd, glob, os, json, joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score

frames = []
for f in glob.glob("data/*.csv"):
    d = pd.read_csv(f)
    d = d.sample(min(len(d), 50000), random_state=42)
    d["attack"] = os.path.basename(f).replace(".pcap.csv", "")
    frames.append(d)
df = pd.concat(frames)

X = df.drop(columns=["attack", "label"], errors="ignore").select_dtypes("number")
X = X.replace([float("inf"), float("-inf")], 0).fillna(0).clip(-1e9, 1e9)
y = df["attack"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

# rank features by how useful they are
full = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1).fit(X_tr, y_tr)
ranking = [c for _, c in sorted(zip(full.feature_importances_, X.columns), reverse=True)]

# try the model with fewer and fewer features
rows = []
for n in [1, 2, 3, 5, 10, len(X.columns)]:
    cols = ranking[:n]
    m = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1).fit(X_tr[cols], y_tr)
    p = m.predict(X_te[cols])
    rows.append({"features": n,
                 "accuracy": round(accuracy_score(y_te, p), 4),
                 "macro_f1": round(f1_score(y_te, p, average="macro"), 4)})
    print(rows[-1])
pd.DataFrame(rows).to_csv("feature_selection_results.csv", index=False)

# save a small model that uses the top 5 features
best = ranking[:5]
final = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1).fit(X_tr[best], y_tr)
joblib.dump(final, "model.joblib")
json.dump(best, open("features.json", "w"))
print("Saved model.joblib and features.json using:", best)