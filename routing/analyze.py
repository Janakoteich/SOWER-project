"""Summarise the ONE MessageStatsReports of all variants.

For every variant and metric: mean over the 20 runs and 95% confidence
interval mean +/- 1.96 s / sqrt(n) (Eq. 10 of the manuscript). Paired
Wilcoxon signed-rank tests compare BatonRelay, and Spray and Wait, with every other variant over
the 20 shared traffic/mobility seeds.

Copies overhead is reported in two forms:
  CO        = (N - M) / M with N = created + relayed copies and M = created
              messages, i.e. relayed / created (Eq. 9 of the manuscript)
  overhead  = ONE's overhead_ratio = (relayed - delivered) / delivered
"""
import glob
import json
import os
import re
import sys
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
# usage: python3 analyze.py [reports folder under results/]  (default: reports_main)
REPORTS = os.path.join("results", sys.argv[1] if len(sys.argv) > 1 else "reports_main")
SUFFIX = ""
METRICS = ["delivery_prob", "latency_avg", "buffertime_avg", "hopcount_avg",
           "CO", "overhead_ratio"]


def parse(path):
    vals = {}
    for line in open(path):
        m = re.match(r"(\w+): ([-\d.NaE]+)", line.strip())
        if m:
            try:
                vals[m.group(1)] = float(m.group(2))
            except ValueError:
                vals[m.group(1)] = np.nan
    if "relayed" not in vals:  # simulation still running
        return None
    vals["CO"] = vals["relayed"] / vals["created"]
    vals["run"] = int(re.search(r"_run(\d+)_", os.path.basename(path)).group(1))
    return vals


rows = []
for path in sorted(glob.glob(os.path.join(HERE, REPORTS, "*_MessageStatsReport.txt"))
                   + glob.glob(os.path.join(HERE, REPORTS, "*", "*_MessageStatsReport.txt"))):
    r = parse(path)
    if r is None:
        continue
    r["variant"] = re.sub(r"_run\d+_MessageStatsReport.txt$", "", os.path.basename(path))
    rows.append(r)
df = pd.DataFrame(rows).sort_values(["variant", "run"])
df.to_csv(os.path.join(HERE, "results", "all_runs.csv"), index=False)

summary = {}
for v, g in df.groupby("variant"):
    s = {"n_runs": len(g)}
    for m in METRICS:
        x = g[m].dropna()
        half = 1.96 * x.std(ddof=1) / np.sqrt(len(x))
        s[m] = {"mean": x.mean(), "ci95": [x.mean() - half, x.mean() + half]}
    summary[v] = s

def paired_tests(reference):
    ref = df[df.variant == reference].set_index("run")
    tests = {}
    for v in df.variant.unique():
        if v == reference:
            continue
        other = df[df.variant == v].set_index("run")
        common = ref.index.intersection(other.index)
        tests[v] = {}
        for m in METRICS:
            a, b = ref.loc[common, m], other.loc[common, m]
            p = wilcoxon(a, b).pvalue if len(common) > 5 and (a - b).abs().sum() > 0 else np.nan
            tests[v][m] = {"median_diff": float((a - b).median()), "p_value": float(p)}
    return tests


tests = paired_tests("BatonRelay")
tests_snw = paired_tests("SprayAndWait") if "SprayAndWait" in set(df.variant) else {}

json.dump({"summary": summary, "wilcoxon_vs_BatonRelay": tests,
           "wilcoxon_vs_SprayAndWait": tests_snw},
          open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1, default=float)

order = ["BatonRelay", "BatonRelayReversed", "BatonRelayNoisy", "BatonRelayRandom",
         "Epidemic", "Prophet", "SprayAndWait"]
print(f"{'variant':20s}" + "".join(f"{m:>26s}" for m in METRICS))
for v in [o for o in order if o in summary]:
    s = summary[v]
    print(f"{v:20s}" + "".join(
        f"{s[m]['mean']:10.2f} [{s[m]['ci95'][0]:.2f},{s[m]['ci95'][1]:.2f}]".rjust(26)
        for m in METRICS) + f"  n={s['n_runs']}")
