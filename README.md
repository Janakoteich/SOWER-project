# SOWER project

Code and results accompanying the article

> J. Koteich, N. Mitton, R. Wolhuter, *A Context-Aware, Privacy-Preserving Opportunistic Forwarding Strategy Driven by Wireless-Inferred Crowd Mobility*, submitted to **Ad Hoc Networks** (Elsevier).

The repository contains the two technical parts of the article:

| Folder | Content | Article |
|---|---|---|
| [`ml/`](ml/) | Mobility-context classification from WiFi and BLE traces: feature extraction, the cascaded **B-model** (static / mobile) and **M-model** (ten real-life contexts), evaluation within known sessions and on unseen sessions, feature importance | Section 4 (Tables 7-8) |
| [`routing/`](routing/) | **BatonRelay** for the ONE simulator, the simulation scenario, the run scripts, raw simulation reports, and the analysis scripts | Section 5 (Tables 11-13, Fig. 17) |

## Data

The classification uses the public **PILOT** dataset (WiFi, BLE, LoRa and inertial traces, about 90 hours, pseudonymized):
<https://github.com/Janakoteich/PILOT-Dataset-Collection-of-Multi-communication-Technologies>

## Quick start

```bash
pip install -r requirements.txt

# Classification (Section 4.8)
git clone https://github.com/Janakoteich/PILOT-Dataset-Collection-of-Multi-communication-Technologies pilot
cd ml
python3 features.py ../pilot          # builds features_60s.csv and features_120s.csv
python3 evaluate.py                   # results.json + predictions (about 20 min)
python3 importance.py                 # importance.json
python3 level_confusion.py            # mobility-level error rates used in Section 5.4.3

# Routing (Section 5) - see routing/README.md for installing BatonRelay in ONE
cd ../routing
python3 analyze.py                    # Tables 11-13 from the stored reports
python3 plot_ttl.py                   # Fig. 17
ONE_HOME=/path/to/the-one ./run_main.sh   # re-runs any missing simulation
```

## Reproducibility

Everything needed to reproduce the reported numbers is included: the scenario and router settings, the 20 mobility and traffic seeds, the raw ONE reports of every run, and the scripts that turn them into tables and figures. All randomness is seeded; re-running a simulation reproduces its stored report exactly, and re-building the features from PILOT reproduces the tables used in the article.

Tested with Python 3.13, pandas 3.0, scikit-learn 1.9, LightGBM 4.7, SciPy 1.18, Matplotlib 3.11, OpenJDK 21, and the ONE simulator (`akeranen/the-one`, master).

## Related publications

- J. Koteich, N. Mitton, *Dataset collection of multi-communication technologies monitored in different mobility contexts*, IWCMC 2024, doi:10.1109/IWCMC61514.2024.10592486.
- J. Koteich, N. Mitton, *Machine learning approach for mobility context classification using radio beacons*, MASCOTS 2023.
- J. Koteich, N. Mitton, R. Wolhuter, *Mobility Context Aware Routing Protocol in DTN*, ICOIN 2025, pp. 12-17, doi:10.1109/ICOIN63865.2025.10993180.
