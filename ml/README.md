# Mobility-context classification (Section 4)

Re-implementation of the classification pipeline of the article, applied to the public PILOT release (77 sessions of the ten target contexts).

## Pipeline

1. **Windows.** Each session is cut into non-overlapping windows: 1 min for the B-model (3965 windows) and 2 min for the M-model (1969 windows).
2. **Features** (`features.py`). For each technology (WiFi, BLE) and window, every transmitter gets a contact duration (last minus first time seen) and the mean and standard deviation of its RSSI. Transmitters are grouped by relative contact duration into Long (> 70 % of the window), Medium (30-70 %) and Short (< 30 %) sets, and four statistics are computed per set (count, mean duration, mean RSSI, mean RSSI deviation): 12 features per technology, 24 in total. No identifier (MAC, BSSID, SSID) is used as an input.
3. **Models** (`evaluate.py`). LightGBM classifiers with default settings: the **B-model** predicts static / mobile; the **M-model** predicts one of ten contexts (Home, Office, Conference, Bus, Metro, Train, Pedestrian, University, Restaurant, Car) and receives the B-model probability as an extra input, always computed out-of-fold.
4. **Evaluation protocols**:
   - `random`: stratified 70 % / 30 % window-level split (5 seeds), the protocol of the original thesis;
   - `group5`: session-grouped 5-fold cross-validation (5 seeds): the windows of a session are never split between training and test;
   - `loso`: leave-one-session-out cross-validation.
   95 % confidence intervals are obtained by bootstrap resampling of whole sessions.

## Files

| File | Output | Article |
|---|---|---|
| `features.py <pilot_path>` | `features_60s.csv`, `features_120s.csv` | Section 4.3 |
| `evaluate.py` | `results.json`, `predictions_<model>_<protocol>.csv` | Tables 7-8 |
| `importance.py` | `importance.json` (gain-based, WiFi vs BLE share) | Section 4.8 |
| `level_confusion.py` | `level_confusion.json`: P(perceived mobility level \| true level) | Section 5.4.3 |

The `results/` folder holds the outputs used in the article.

## Main results (`results/results.json`)

| Model | Window-level 70/30 | Session-grouped 5-fold | Leave-one-session-out |
|---|---|---|---|
| B-model accuracy | 0.99 | 0.90 | 0.93 |
| M-model accuracy (balanced) | 0.93 (0.85) | 0.68 (0.49) | 0.68 (0.48) |
