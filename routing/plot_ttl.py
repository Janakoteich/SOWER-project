"""Fig. 17: effect of the TTL on four metrics (scenario T).

TTL 300 min uses the 20-run main experiment (results/reports_main/); the other TTLs
use runs 1-5 (results/reports_ttl/ttl<T>/). Error bars are 95% confidence intervals.
Writes results/figures/ttl_<metric>.pdf
"""
import glob
import os
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "figures")
PROTOCOLS = [("BatonRelay", "BatonRelay", "o"), ("Epidemic", "Epidemic", "s"),
             ("Prophet", "PRoPHET", "^"), ("SprayAndWait", "Spray and Wait", "D")]
METRICS = [("CO", "Copies overhead (CO)", "copies"),
           ("buffertime_avg", "Average buffer time (s)", "buffer"),
           ("delivery_prob", "Delivery ratio", "delivery"),
           ("latency_avg", "Average latency (s)", "latency")]


def read(path):
    v = {}
    for line in open(path):
        m = re.match(r"(\w+): ([-\d.]+)", line.strip())
        if m:
            v[m.group(1)] = float(m.group(2))
    if "relayed" not in v:
        return None
    v["CO"] = v["relayed"] / v["created"]
    return v


rows = []
for ttl, pattern in [(300, os.path.join(HERE, "results", "reports_main", "*_MessageStatsReport.txt"))] + \
        [(t, os.path.join(HERE, "results", "reports_ttl", f"ttl{t}", "*_MessageStatsReport.txt"))
         for t in (240, 180, 120, 60, 30)]:
    for path in glob.glob(pattern):
        name = os.path.basename(path)
        variant = re.sub(r"_run\d+_MessageStatsReport.txt$", "", name)
        r = read(path)
        if r is None or variant not in dict((p[0], 1) for p in PROTOCOLS):
            continue
        r.update(ttl=ttl, variant=variant)
        rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, "results", "ttl_runs.csv"), index=False)

os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 9, "font.family": "serif"})
for metric, ylabel, short in METRICS:
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    for key, label, marker in PROTOCOLS:
        g = df[df.variant == key].groupby("ttl")[metric]
        mean, half = g.mean(), 1.96 * g.std(ddof=1) / np.sqrt(g.count())
        ax.errorbar(mean.index, mean.values, yerr=half.values, marker=marker,
                    ms=4, capsize=2, lw=1, label=label)
    ax.set_xlabel("TTL (min)")
    ax.set_ylabel(ylabel)
    ax.set_xticks([30, 60, 120, 180, 240, 300])
    ax.grid(alpha=0.3)
    if short == "delivery":
        ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ttl_{short}.pdf"))
    plt.close(fig)
print(df.groupby(["variant", "ttl"])[[m for m, _, _ in METRICS]].mean().round(2).to_string())
