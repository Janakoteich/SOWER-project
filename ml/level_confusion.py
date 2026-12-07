"""Map M-model leave-one-session-out predictions onto the four BatonRelay
mobility levels (1 fixed, 2 pedestrian, 3 car, 4 bus) and write the
row-normalised confusion matrix used by the noisy-label simulations."""
import json
import pandas as pd

TRUE = {"Home": 1, "Office": 1, "Conference": 1, "University": 1, "Restaurant": 1,
        "Pedestrian": 2, "Car": 3, "Bus": 4}
PRED = dict(TRUE, Train=4, Metro=4)

d = pd.read_csv("predictions_M_loso.csv")
d = d[d["label"].isin(TRUE)]
cm = pd.crosstab(d["label"].map(TRUE), d["m_pred"].map(PRED), normalize="index")
cm = cm.reindex(index=[1, 2, 3, 4], columns=[1, 2, 3, 4], fill_value=0.0)
print(cm.round(3))
json.dump(cm.values.tolist(), open("level_confusion.json", "w"))
print("ONE setting:")
for i, row in zip([1, 2, 3, 4], cm.values):
    print(f"BatonRelayRouter.confusion{i} = " + ",".join(f"{v:.4f}" for v in row))
