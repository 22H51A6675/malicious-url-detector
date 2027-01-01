import csv
import io
import math
import ipaddress
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from Feature_Extractor import extract_features

MODEL = Path(__file__).parent / "models" / "candidate.keras"
LABELS = ["Network location length", "Path length", "First directory length",
          "Hyphens", "At signs", "Question marks", "Percent signs", "Dots",
          "Equals signs", "http occurrences (includes https)", "https occurrences",
          "www occurrences", "Digits", "Letters", "Path slashes", "IP pattern (-1 match, 1 otherwise)"]


def validate(url):
    if len(url) > 4096 or re.search(r'[\s\x00-\x1f\x7f\\]', url):
        raise ValueError("Use a URL without spaces or backslashes, up to 4096 characters.")
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Include http:// or https:// and a hostname.")
    if p.username is not None or p.netloc.endswith(":") or p.port == 0:
        raise ValueError("Remove embedded credentials or correct the port.")
    host = p.hostname.rstrip(".")
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    host = host.encode("idna").decode("ascii")
    if (len(host) > 253 or "." not in host or host.split(".")[-1].isdigit()
            or any(not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", x)
                   for x in host.split("."))):
        raise ValueError("Enter a valid domain or IP address.")
    return host


@lru_cache(maxsize=2)
def load_model(path):
    from tensorflow import keras
    return keras.models.load_model(path, compile=False)


def get_prediction(url, model_path=MODEL, extractor=extract_features):
    import numpy as np
    validate(url)
    values = np.asarray([extractor(url)], dtype=np.float32)
    model = load_model(str(Path(model_path).resolve()))
    score = float(model(values, training=False)[0, 0]) * 100
    if not math.isfinite(score) or not 0 <= score <= 100:
        raise RuntimeError("Invalid model output")
    return score


def report(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["Time (UTC)", "Host", "Primary (%)", "Structural (%)", "Prediction"])
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()
