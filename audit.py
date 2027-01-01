"""Compare both frozen models on the evaluation split without visiting any URL."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from tensorflow import keras
from Feature_Extractor import extract_features as original
from features_v4 import extract_features
from decision import decide

def audit(csv, split):
    ids = np.load(split)
    digest = hashlib.sha256(Path(csv).read_bytes()).hexdigest()
    assert digest == str(ids["sha"]) == json.loads(Path("metrics.json").read_text())["csv_sha256"]
    df = pd.read_csv(csv, keep_default_na=False).iloc[ids["test"]]
    def scores(name, fn):
        model = keras.models.load_model("models/" + name, compile=False)
        x = np.asarray([fn(url) for url in df.url], dtype=np.float32)
        return model.predict(x, batch_size=512, verbose=0).ravel()
    a = scores("candidate.keras", original)
    b = scores("structural.keras", extract_features)
    print("Structural comparison", pd.crosstab(df.label.to_numpy(), b >= .5))
    results = [decide(float(x)*100) for x in a]
    print(pd.crosstab(df.label.to_numpy(), results))
    subset = (df.result == 0) & ~df.url.str.startswith("https://www.")
    print("Benign outside common prefix", int(subset.sum()), "original flags", int((a[subset]>=.5).sum()))
    print(pd.Series(results)[subset.to_numpy()].value_counts())
    print("Original false alarms and misses", int(((a>=.5)&(df.result==0)).sum()), int(((a<.5)&(df.result==1)).sum()))

if __name__ == "__main__":
    audit(*sys.argv[1:])
