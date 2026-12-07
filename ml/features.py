"""Window-level feature extraction for the PILOT dataset.

Reimplements the feature pipeline described in the manuscript (Section 4):
each session is cut into non-overlapping windows of fixed length; within a
window, every unique MAC/BSSID gets a contact duration (last - first time
seen) and the mean/std of its RSSI. Devices are then grouped by relative
contact duration into Long (>70% of the window), Medium (30-70%) and Short
(<30%) sets, and four statistics are computed per set, giving 12 features
per technology (24 in total).
"""
import os
import numpy as np
import pandas as pd

STATIC = {"Home", "Office", "Conference", "University", "Restaurant", "Bus_Station"}
SETS = {"L": (0.70, np.inf), "M": (0.30, 0.70), "S": (-np.inf, 0.30)}


def _read(path, id_col):
    if not os.path.isfile(path):
        return None
    df = pd.read_csv(path, usecols=["Time", id_col, "rssi"])
    df = df.dropna(subset=["Time", id_col, "rssi"])
    if df.empty:
        return None
    t = pd.to_timedelta(df["Time"].astype(str), errors="coerce").dt.total_seconds()
    df = df.assign(t=t).dropna(subset=["t"])
    # sessions that cross midnight
    jumps = (df["t"].diff() < -12 * 3600).cumsum()
    df["t"] = df["t"] + jumps * 86400
    return df.rename(columns={id_col: "id"})[["t", "id", "rssi"]]


def _set_features(win, window_s, prefix):
    out = {}
    if win is None:
        for s in SETS:
            for f in ("n", "dur", "rssi_mean", "rssi_std"):
                out[f"{prefix}_{s}_{f}"] = np.nan
        return out
    g = win.groupby("id")
    per = pd.DataFrame({
        "dur": (g["t"].max() - g["t"].min()) / window_s,
        "rssi_mean": g["rssi"].mean(),
        "rssi_std": g["rssi"].std().fillna(0.0),
    })
    for s, (lo, hi) in SETS.items():
        sub = per[(per["dur"] > lo) & (per["dur"] <= hi)] if s != "S" else per[per["dur"] < 0.30]
        out[f"{prefix}_{s}_n"] = len(sub)
        for f in ("dur", "rssi_mean", "rssi_std"):
            out[f"{prefix}_{s}_{f}"] = sub[f].mean() if len(sub) else 0.0
    return out


def session_windows(session_dir, window_s):
    wifi = _read(os.path.join(session_dir, "CSV", "wifi.csv"), "bssid")
    ble = _read(os.path.join(session_dir, "CSV", "ble.csv"), "mac")
    present = [d for d in (wifi, ble) if d is not None]
    if not present:
        return []
    t0 = min(d["t"].min() for d in present)
    t1 = max(d["t"].max() for d in present)
    rows = []
    for k in range(int((t1 - t0) // window_s)):
        a, b = t0 + k * window_s, t0 + (k + 1) * window_s
        w = wifi[(wifi["t"] >= a) & (wifi["t"] < b)] if wifi is not None else None
        bl = ble[(ble["t"] >= a) & (ble["t"] < b)] if ble is not None else None
        if (w is None or w.empty) and (bl is None or bl.empty):
            continue
        r = {"window": k}
        r.update(_set_features(w if w is not None and not w.empty else (None if wifi is None else w), window_s, "wifi"))
        r.update(_set_features(bl if bl is not None and not bl.empty else (None if ble is None else bl), window_s, "ble"))
        rows.append(r)
    return rows


def build(root, window_s, exclude=("Bus_Station",)):
    rows = []
    for top in ("Static", "Mobile"):
        for cls in sorted(os.listdir(os.path.join(root, top))):
            if cls in exclude:
                continue
            for sess in sorted(os.listdir(os.path.join(root, top, cls))):
                for r in session_windows(os.path.join(root, top, cls, sess), window_s):
                    r.update({"session": f"{cls}/{sess}", "label": cls,
                              "mobile": int(cls not in STATIC)})
                    rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Build the window-level feature tables.")
    ap.add_argument("pilot", help="path to a clone of the PILOT dataset repository")
    args = ap.parse_args()
    for w in (60, 120):  # B-model: 1-min windows, M-model: 2-min windows
        df = build(args.pilot, w)
        df.to_csv(f"features_{w}s.csv", index=False)
        print(f"features_{w}s.csv: {len(df)} windows, {df.session.nunique()} sessions")
