import json
from pathlib import Path
from datetime import datetime, timezone
import streamlit as st
from API import validate, LABELS, get_prediction, report, extract_features

st.set_page_config(page_title="Malicious URL Detector", page_icon="🔎")
st.caption("URL ANALYSIS   /   16 FEATURES   •   LOCAL MODEL")
st.title("Malicious URL Detector")
st.write("Check a link’s structure without opening the website.")
state = st.session_state
state.setdefault("history", [])

with st.form("check", clear_on_submit=True):
    raw = st.text_input("Website URL", placeholder="https://example.com/path", max_chars=4096)
    submitted = st.form_submit_button("Analyze URL", type="primary")
st.caption("Avoid private links and tokens. Session history keeps only the host, time and result.")

if submitted:
    state.pop("result", None)
    url = raw.strip()
    try:
        host = validate(url)
    except ValueError as exc:
        st.warning(str(exc))
    else:
        try:
            with st.spinner("Scoring URL features…"):
                score = get_prediction(url)
            label = "Flagged" if score >= 50 else "Low score"
            state.result = (host, score, label, extract_features(url))
            state.history.insert(0, {"Time (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                                     "Host": host, "Score (%)": f"{score:.2f}", "Prediction": label})
            del state.history[50:]
        except Exception as exc:
            st.error(f"Prediction failed ({type(exc).__name__}). Check the model file and run python verify.py.")

if "result" in state:
    host, score, label, values = state.result
    with st.container(border=True):
        st.text(host)
        left, right = st.columns(2)
        left.metric("Model score", ">99.99%" if 99.995 <= score < 100 else f"{score:.2f}%")
        right.metric("Decision threshold", "50%")
        st.progress(score / 100)
        if score >= 50:
            st.error("Flagged by the model. Avoid opening this link.")
        else:
            st.info("Below threshold. This link could still be unsafe.")
        st.caption("The score is a model output. This tool does not inspect page content or verify the site.")
        with st.expander("Inspect all 16 input features"):
            st.dataframe([{"Feature": k, "Value": v} for k, v in zip(LABELS, values)], hide_index=True)

st.subheader("Session history")
if state.history:
    st.dataframe(state.history, hide_index=True)
    a, b = st.columns(2)
    a.download_button("Download CSV", report(state.history), "url-report.csv", "text/csv")
    if b.button("Clear session history"):
        state.history = []
        state.pop("result", None)
        st.rerun()
else:
    st.caption("Your last 50 analyses will appear here.")


st.divider()
st.subheader("Model performance")
st.caption("Saved evaluation · 90,034 test URLs · Separate hostnames across splits")
metrics = json.loads(Path(__file__).with_name("metrics.json").read_text())
for cell, name, key in zip(st.columns(4), ["Accuracy", "Precision", "Recall", "F1"],
                           ["accuracy_score", "precision_score", "recall_score", "f1_score"]):
    cell.metric(name, f"{metrics[key]:.2%}")
st.caption(f"ROC-AUC {metrics['roc_auc']:.4f}  ·  Malicious is the positive class")
tn, fp, fn, tp = metrics["confusion_matrix_TN_FP_FN_TP"]
with st.container(border=True):
    st.markdown("**Confusion matrix**")
    for row in [("Actual class", "Predicted benign", "Predicted malicious"),
                ("Benign", f":green[{tn:,} correct]", f":orange[{fp:,} false alarms]"),
                ("Malicious", f":orange[{fn:,} missed]", f":green[{tp:,} detected]")]:
        for cell, label in zip(st.columns(3), row):
            cell.markdown(label)
    st.caption("These figures describe the saved test run. New links may behave differently.")
