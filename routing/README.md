# BatonRelay routing evaluation (Section 5)

## BatonRelay

`BatonRelayRouter.java` implements Algorithm 1 of the article for the [ONE simulator](https://github.com/akeranen/the-one). On every contact, the two nodes exchange their mobility level mu; the carrier forwards a copy of each message to the peer if the peer's level is strictly higher than its own, and keeps its own copy. Messages are always delivered directly when the destination is met. No contact history is stored.

Mobility levels follow the node group: fixed = 1, pedestrian = 2, car = 3, bus = 4. The setting `BatonRelayRouter.mode` selects:

| Mode | Mobility levels | Article |
|---|---|---|
| `oracle` | true level of each node | Tables 11-12 |
| `reversed` | true levels, forwarding to *lower* mobility | Table 11 |
| `noisy` | every 120 s, each node advertises a level drawn from the classifier's error rates (`BatonRelayRouter.confusion1..4`, from `ml/level_confusion.py`) | Table 13 |
| `random` | every 120 s, a level drawn uniformly at random | Table 13 |

## Installation

```bash
git clone https://github.com/akeranen/the-one.git
cp BatonRelayRouter.java the-one/src/routing/
cd the-one && ./compile.sh
```

## Scenario (`settings/scenario.txt`)

Helsinki map shipped with ONE, 12 simulated hours, 134 nodes: 80 pedestrians (two groups, 5 MB and 10 MB buffers), 40 cars (50 MB), 8 fixed nodes (500 MB), and 6 buses (200 MB) modelled as the trams of the ONE reference scenario (three fixed lines, a Bluetooth interface plus a 10 Mbit/s, 1000 m interface). Bluetooth: 250 kB/s, 10 m. One message every 25-35 s (500 kB-1 MB), TTL 300 min. Baselines use the ONE reference settings: binary Spray and Wait with 6 copies; PRoPHET with a 30 s aging unit. Run *k* (1-20) uses mobility seed *k* and traffic prefix `Rk_`, identical for every protocol, so that protocols can be compared run by run.

## Running

```bash
ONE_HOME=/path/to/the-one ./run_main.sh   # 7 variants x 20 runs -> results/reports_main/
ONE_HOME=/path/to/the-one ./run_ttl.sh    # TTL sweep, 4 protocols x 5 TTLs x 5 runs -> results/reports_ttl/
python3 analyze.py                        # means, 95% CIs, paired Wilcoxon tests -> results/summary.json
python3 plot_ttl.py                       # Fig. 17 -> results/figures/
```

Both run scripts skip runs whose report already exists, so they can be interrupted and resumed; set `PARALLEL` to change the number of simultaneous simulations (default 4). All reports of the article are included in `results/`.

## Metrics

Delivery ratio, average latency, average buffer time and average hop count come from ONE's `MessageStatsReport`. The copies overhead is CO = (N - M) / M, where N is the number of message copies created (originals plus relays) and M the number of original messages, i.e. relayed / created.
