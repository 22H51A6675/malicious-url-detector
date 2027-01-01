# Malicious URL Detector

A local Streamlit dashboard for inspecting the 16 numerical features of a URL and scoring them with the retrained Keras MLP. The app does not visit submitted sites. A low score cannot establish safety. The score is not a calibrated probability.

## Held-out evaluation

The [saved training run](metrics.json) used 450,167 rows after excluding 9 unparseable hosts. The split assigned 288,104 rows to training, 72,029 to validation and 90,034 to testing. No exact normalized hostname crossed splits. Related subdomains can still share a parent domain.

| Accuracy | Precision | Recall | F1 | ROC-AUC |
|---:|---:|---:|---:|---:|
| 99.65% | 99.29% | 99.22% | 99.26% | 0.9979 |

| Actual class | Predicted benign | Predicted malicious |
|---|---:|---:|
| Benign | 68,999 | 149 |
| Malicious | 162 | 20,724 |

The positive class is malicious. At a threshold of 0.5 the model missed 162 malicious examples. Performance on new traffic can differ.

## Reference predictions

| Input | Original H5 | Current Keras |
|---|---:|---:|
| `https://www.google.com` | 0.95% | 0.73% |
| `https://www.amazon.in` | 1.04% | 0.75% |
| `http://192.0.2.10/login/verify-account?id=123456` (synthetic) | 98.51% | >99.99% |

## Earlier dashboard screenshots (original H5 scores)

| Below threshold · 0.95% | Flagged · 98.51% |
| --- | --- |
| ![Google URL analysis](docs/dashboard/low.webp) | ![Synthetic IP URL analysis](docs/dashboard/flagged.webp) |

<details>
<summary>Inspect input features and session history</summary>

| Google example | Synthetic example |
| --- | --- |
| ![Feature counts](docs/dashboard/features.webp) | ![URL features and two session results](docs/dashboard/history.webp) |

</details>

## Windows PowerShell

Open the repository root in VS Code. Use Python 3.13 and run each command separately.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m streamlit run Main.py
```

If the original app is running, stop it with Ctrl+C first. Enter a complete HTTP or HTTPS URL. Avoid private links. Download CSV exports up to 50 session results including hostnames, times, scores and decisions. Clear session history removes the displayed results and session records. Downloaded CSVs stay on disk.

## How it works

Run the Streamlit dashboard through `Main.py`. The default model is `models/candidate.keras`. The previous H5 file is retained for comparison.

Main.py validates the address and presents the results. API.py caches one model per Python process, loads it without the training optimizer, and classifies unrounded scores at or above 50% as flagged. Restart after replacing the model. Feature_Extractor.py and Url_Features.py preserve the original feature order and heuristics. The IP pattern feature is a legacy heuristic, not a comprehensive IP parser.

The model uses 16 inputs, three ReLU layers (32, 16, 8), and a sigmoid output. verify.py checks three reference scores and cache reuse. These are regression checks, not an accuracy evaluation. test_app.py uses mock scores for the UI tests.

[Source repository](https://github.com/22H51A6675/malicious-url-detector)

## Retrain separately

Use the original CSV with columns `url,label,result` and labels benign=0 and malicious=1. The standalone ZIP excludes the dataset. The repository copy is at `archive/urldata.csv`. Verify the CSV hash against metrics.json before comparing runs.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-training.txt
.\.venv\Scripts\python.exe evaluate_urls.py archive/urldata.csv
.\.venv\Scripts\python.exe evaluate_urls.py archive/urldata.csv --train
```

The script uses seed 42, training-only normalization and class weights, and validation-based early stopping. It writes split indices, a new model and metrics under `url-evaluation/` without replacing the dashboard model. Library versions and hardware can affect results.

