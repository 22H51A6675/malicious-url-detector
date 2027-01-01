"""Run from the detector folder. Default mode only audits the split."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

SEED = 42


def host(url):
    try:
        text = url.strip()
        parsed = urlsplit(text if text.lower().startswith(("http://", "https://", "ftp://")) else "//" + text.removeprefix("//"))
        return (parsed.hostname or "").lower().rstrip(".").encode("idna").decode()
    except ValueError:
        return ""


def split(y, groups, k):
    folds = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=SEED)
    return next(folds.split(np.zeros(len(y)), y, groups))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    parser.add_argument("--train", action="store_true")
    args = parser.parse_args()
    df = pd.read_csv(args.csv, usecols=["url", "label", "result"], keep_default_na=False)
    if df.url.duplicated().any() or not df.label.map({"benign":0,"malicious":1}).eq(df.result).all():
        raise ValueError("Unexpected duplicates or label mapping. Inspect CSV first.")
    groups = df.url.map(host).to_numpy()
    print("Unparseable hosts excluded:", int((groups == "").sum()))
    keep = groups != ""
    ids = np.flatnonzero(keep)
    groups = groups[keep]
    urls = df.url.to_numpy()[keep]
    y = df.result.to_numpy(dtype=int)[keep]
    print("Rows retained:", len(y), "Unique hosts:", len(set(groups)))
    dev, test = split(y, groups, 5)
    a, b = split(y[dev], groups[dev], 5)
    train, val = dev[a], dev[b]
    partitions = {"train":train, "validation":val, "test":test}
    seen = set()
    for name, idx in partitions.items():
        hosts = set(groups[idx])
        if seen.intersection(hosts) or len(set(y[idx])) != 2:
            raise ValueError("Invalid split")
        seen.update(hosts)
        print(name, len(idx), "rows,", len(hosts), "hosts, malicious %.2f%%" % (100*y[idx].mean()))
    print("Shared hostnames: 0")
    root = Path("url-evaluation")
    root.mkdir(exist_ok=True)
    fingerprint = hashlib.sha256(args.csv.read_bytes()).hexdigest()
    manifest = root / "split.npz"
    if manifest.exists():
        with np.load(manifest) as old:
            if str(old["sha"]) != fingerprint or any(not np.array_equal(old[n], ids[i]) for n,i in partitions.items()):
                raise ValueError("Existing split differs. Use a fresh working folder.")
    else:
        np.savez_compressed(manifest, sha=fingerprint, **{n:ids[i] for n,i in partitions.items()})
    print("Split verified:", manifest)
    if not args.train:
        return
    from Feature_Extractor import extract_features
    from tensorflow import keras
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, roc_auc_score
    model_path = root / "candidate.keras"
    if model_path.exists():
        raise FileExistsError("Candidate already exists. No model overwritten.")
    keras.utils.set_random_seed(SEED)
    def features(idx):
        return np.asarray([extract_features(urls[i]) for i in idx], dtype=np.float32)
    print("Extracting training features offline...")
    x = features(train)
    norm = keras.layers.Normalization()
    norm.adapt(x)
    model = keras.Sequential([keras.Input((16,)), norm, keras.layers.Dense(32, activation="relu"),
        keras.layers.Dense(16, activation="relu"), keras.layers.Dense(8, activation="relu"),
        keras.layers.Dense(1, activation="sigmoid")])
    model.compile(optimizer="adam", loss="binary_crossentropy")
    weights = {i:len(train)/(2*int((y[train]==i).sum())) for i in (0,1)}
    model.fit(x, y[train], validation_data=(features(val),y[val]), class_weight=weights,
              epochs=10, batch_size=256, verbose=2,
              callbacks=[keras.callbacks.EarlyStopping(monitor="val_loss", patience=2, restore_best_weights=True)])
    scores = model.predict(features(test), batch_size=512, verbose=0).ravel()
    pred = scores >= 0.5
    truth = y[test]
    metrics = {f.__name__:float(f(truth,pred)) for f in (accuracy_score,precision_score,recall_score,f1_score)}
    metrics.update(roc_auc=float(roc_auc_score(truth,scores)), threshold=0.5,
                   confusion_matrix_TN_FP_FN_TP=confusion_matrix(truth,pred,labels=[0,1]).ravel().tolist(),
                   csv_sha256=fingerprint, seed=SEED)
    model.save(model_path)
    result = json.dumps(metrics, indent=2)
    (root/"metrics.json").write_text(result, encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
