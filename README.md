# Malicious URL Detector

[Open the Streamlit demo](https://chandra-malicious-url-detector.streamlit.app/)

Two Keras classifiers inspect URL structure without visiting the website. The server receives the URL, so avoid private links or tokens. Neither model verifies website content or identity.

## Why two models?

345,021 of 345,738 benign examples in the source CSV started with `https://www.`, compared with 769 of 104,438 malicious examples. The original model relied heavily on this shortcut. The structural model removes the scheme and leading www before computing 16 features. Neither model uses an allowlist.

The original score must reach 50 and the structural score must reach 60 for **Flagged**. Otherwise, original scores of 50 or higher or structural scores of 90 or higher trigger **Needs review**. Verify these destinations independently. Remaining results show **Low score**, which does not guarantee safety. These thresholds are heuristic and scores are uncalibrated.

## Development audit

| Actual class | Low score | Needs review | Flagged |
|---|---:|---:|---:|
| Benign | 68,237 | 866 | 45 |
| Malicious | 121 | 5,710 | 15,055 |

The 90,034 examples have separate hostnames from training. The decision policy was adjusted after inspecting this set, so these counts are descriptive. Independent validation on newer domains is pending. Compared with the original model, fewer benign URLs receive direct flags (45 vs 149), but 866 require review. Review is an unresolved warning, not a correct prediction.

## Historical V3 single-model results

The following metrics, reference predictions and screenshots describe earlier versions only.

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

## Reproduce the audit

Use Python 3.13 and the repository CSV. The two frozen models are in `models/`. The original and structural training scripts use the same split, training-only normalization and class weights. The commands below generate the split manifest and audit the deployed models.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-training.txt
.\.venv\Scripts\python.exe evaluate_urls.py archive/urldata.csv
.\.venv\Scripts\python.exe audit.py archive/urldata.csv url-evaluation-v4/split.npz
```

To train separately, run evaluate_urls.py with the CSV and --train for the structural model or train_original.py for V3. Outputs stay separate from deployed weights. See structural_metrics.json for the structural model alone and metrics.json for the original.
