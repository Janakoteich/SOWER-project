"""Evaluate the B-model and the cascaded M-model under three protocols.

  random   - stratified 70/30 window-level split (protocol of the original
             submission), repeated with 5 seeds
  group5   - stratified session-grouped 5-fold cross-validation: all windows
             of a session fall in the same fold
  loso     - leave-one-session-out

For the M-model, the B-model output used as an extra input feature is always
produced out-of-fold (inner grouped CV on the training sessions), so no test
information reaches training.
"""
import json
import sys
import warnings
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, f1_score,
                             precision_recall_fscore_support, confusion_matrix)
from sklearn.model_selection import (StratifiedGroupKFold, GroupKFold,
                                     LeaveOneGroupOut, train_test_split)

warnings.filterwarnings("ignore")
SEED = 0
CLASSES = ["Home", "Office", "Conference", "Bus", "Metro", "Train",
           "Pedestrian", "University", "Restaurant", "Car"]


def model():
    return LGBMClassifier(random_state=SEED, verbose=-1)


def feats(df):
    return [c for c in df.columns if c.startswith(("wifi_", "ble_"))]


def b_oof(X, y, groups, n=5):
    """Out-of-fold B-model probabilities on the training set."""
    p = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=min(n, len(np.unique(groups)))).split(X, y, groups):
        m = model().fit(X.iloc[tr], y.iloc[tr])
        p[te] = m.predict_proba(X.iloc[te])[:, 1]
    return p


def run_fold(df, tr, te, F):
    Xtr, Xte = df.iloc[tr][F], df.iloc[te][F]
    b = model().fit(Xtr, df.iloc[tr]["mobile"])
    b_pred = b.predict(Xte)
    Xtr_m = Xtr.assign(b=b_oof(Xtr, df.iloc[tr]["mobile"], df.iloc[tr]["session"]))
    Xte_m = Xte.assign(b=b.predict_proba(Xte)[:, 1])
    m = model().fit(Xtr_m, df.iloc[tr]["label"])
    return b_pred, m.predict(Xte_m)


def splits(df, protocol, seed):
    y, g = df["label"], df["session"]
    if protocol == "random":
        idx = np.arange(len(df))
        tr, te = train_test_split(idx, test_size=0.3, stratify=y, random_state=seed)
        yield tr, te
    elif protocol == "group5":
        yield from StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(df, y, g)
    elif protocol == "loso":
        yield from LeaveOneGroupOut().split(df, y, g)


def scores(y, p, labels):
    pr, rc, f1, sup = precision_recall_fscore_support(y, p, labels=labels, zero_division=0)
    return {"accuracy": accuracy_score(y, p),
            "balanced_accuracy": balanced_accuracy_score(y, p),
            "macro_f1": f1_score(y, p, labels=labels, average="macro", zero_division=0),
            "per_class": {l: {"precision": a, "recall": b, "f1": c, "support": int(d)}
                          for l, a, b, c, d in zip(labels, pr, rc, f1, sup)}}


def session_bootstrap_ci(df_te, col_true, col_pred, metric, n=1000, seed=SEED):
    rng = np.random.default_rng(seed)
    sess = df_te["session"].unique()
    by = {s: d for s, d in df_te.groupby("session")}
    vals = []
    for _ in range(n):
        d = pd.concat([by[s] for s in rng.choice(sess, len(sess), replace=True)])
        vals.append(metric(d[col_true], d[col_pred]))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def evaluate(df, protocol, seeds):
    F = feats(df)
    out = []
    for seed in seeds:
        pooled = []
        for tr, te in splits(df, protocol, seed):
            bp, mp = run_fold(df, tr, te, F)
            pooled.append(df.iloc[te][["session", "label", "mobile"]].assign(b_pred=bp, m_pred=mp))
        out.append(pd.concat(pooled))
    return out


if __name__ == "__main__":
    win_b, win_m = 60, 120
    res = {}
    for protocol, seeds in (("random", range(5)), ("group5", range(5)), ("loso", [0])):
        r = {}
        for task, win, yt, yp, labels in (("B", win_b, "mobile", "b_pred", [0, 1]),
                                          ("M", win_m, "label", "m_pred", CLASSES)):
            df = pd.read_csv(f"features_{win}s.csv")
            preds = evaluate(df, protocol, seeds)
            runs = [scores(p[yt], p[yp], labels) for p in preds]
            summary = {k: [float(np.mean([x[k] for x in runs])), float(np.std([x[k] for x in runs]))]
                       for k in ("accuracy", "balanced_accuracy", "macro_f1")}
            last = preds[0]
            summary["ci95_session_bootstrap"] = {
                "accuracy": session_bootstrap_ci(last, yt, yp, accuracy_score),
                "balanced_accuracy": session_bootstrap_ci(last, yt, yp, balanced_accuracy_score)}
            summary["per_class"] = runs[0]["per_class"]
            summary["confusion_matrix"] = confusion_matrix(last[yt], last[yp], labels=labels).tolist()
            r[task] = summary
            last.to_csv(f"predictions_{task}_{protocol}.csv", index=False)
            print(protocol, task, {k: [round(v, 3) for v in summary[k]] for k in ("accuracy", "balanced_accuracy", "macro_f1")},
                  summary["ci95_session_bootstrap"], flush=True)
        res[protocol] = r
    json.dump(res, open("results.json", "w"), indent=1, default=float)
