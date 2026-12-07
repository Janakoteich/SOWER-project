"""Gain-based feature importance of the B-model and M-model (R2.7)."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from evaluate import model, feats, b_oof

out = {}
for task, win in (("B", 60), ("M", 120)):
    df = pd.read_csv(f"features_{win}s.csv")
    F = feats(df)
    X = df[F]
    if task == "B":
        m = model().set_params(importance_type="gain").fit(X, df["mobile"])
    else:
        X = X.assign(b=b_oof(X, df["mobile"], df["session"]))
        m = model().set_params(importance_type="gain").fit(X, df["label"])
    imp = pd.Series(m.feature_importances_, index=X.columns)
    imp = imp / imp.sum()
    out[task] = {"wifi_share": float(imp[[c for c in imp.index if c.startswith("wifi_")]].sum()),
                 "ble_share": float(imp[[c for c in imp.index if c.startswith("ble_")]].sum()),
                 "b_model_share": float(imp.get("b", 0.0)),
                 "top10": imp.sort_values(ascending=False).head(10).round(4).to_dict()}
    print(task, json.dumps(out[task], indent=1))
json.dump(out, open("importance.json", "w"), indent=1)
