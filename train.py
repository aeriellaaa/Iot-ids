import pandas as pd, glob, os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

frames = []
for f in glob.glob("data/*.csv"):
    d = pd.read_csv(f)
    d = d.sample(min(len(d), 50000), random_state=42)
    d["attack"] = os.path.basename(f).replace(".pcap.csv", "")
    frames.append(d)
df = pd.concat(frames)
print(df["attack"].value_counts())

X = df.drop(columns=["attack", "label"], errors="ignore").select_dtypes("number")
X = X.replace([float("inf"), float("-inf")], 0).fillna(0).clip(-1e9, 1e9)
y = df["attack"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

model = RandomForestClassifier(n_estimators=50, random_state=42, n_jobs=-1)
model.fit(X_tr, y_tr)
print(classification_report(y_te, model.predict(X_te)))

top = sorted(zip(model.feature_importances_, X.columns), reverse=True)[:5]
print("Top 5 features:", [name for _, name in top])