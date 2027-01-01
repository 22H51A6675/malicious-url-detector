# Malicious URL Detector

A local Streamlit dashboard for inspecting the 16 numerical features of a URL and scoring them with the original Keras MLP. The app does not visit submitted sites. A low score cannot establish safety. The score is not a calibrated probability.

## Dashboard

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

Run the Streamlit dashboard through `Main.py`. The older `app.py` is a separate Flask placeholder.

Main.py validates the address and presents the results. API.py caches one model per Python process, loads it without the training optimizer, and classifies unrounded scores at or above 50% as flagged. Restart after replacing the model. Feature_Extractor.py and Url_Features.py preserve the original feature order and heuristics. The IP pattern feature is a legacy heuristic, not a comprehensive IP parser.

The model uses 16 inputs, three ReLU layers (32, 16, 8), and a sigmoid output. verify.py checks three reference scores and cache reuse. These are regression checks, not an accuracy evaluation. test_app.py uses mock scores for the UI tests.

[Source repository](https://github.com/22H51A6675/malicious-url-detector)
