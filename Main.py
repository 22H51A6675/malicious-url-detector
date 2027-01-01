from datetime import datetime, timezone
import streamlit as st
from decision import decide
import features_v4
from API import MODEL
from API import validate, LABELS, get_prediction, report, extract_features

st.set_page_config(page_title="Malicious URL Detector", page_icon="🔎")
st.caption("URL ANALYSIS   /   16 LEXICAL FEATURES")
st.title("Malicious URL Detector")
st.write("Inspect URL patterns without visiting the website.")
state = st.session_state
if state.get("version") != 5:
    state.pop("result", None)
    state.history = []
    state.version = 5

with st.form("check", clear_on_submit=True):
    raw = st.text_input("Website URL", placeholder="https://example.com/path", max_chars=4096)
    submitted = st.form_submit_button("Analyze URL", type="primary")
st.caption("The app server receives your URL. Avoid private links and tokens. Session history keeps only the host, time and result.")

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
                second = get_prediction(url, MODEL.with_name("structural.keras"), features_v4.extract_features)
            label = decide(score)
            state.result = (host, score, second, label, extract_features(url), features_v4.extract_features(url))
            state.history.insert(0, {"Time (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                                     "Host": host, "Primary (%)": f"{score:.2f}", "Structural (%)": f"{second:.2f}", "Prediction": label})
            del state.history[50:]
        except Exception as exc:
            st.error(f"Prediction failed ({type(exc).__name__}). Check the model file and run python verify.py.")

if "result" in state:
    host, score, second, label, values, other = state.result
    with st.container(border=True):
        st.text(host)
        if label == "Malicious":
            st.error("Prediction: Malicious")
        else:
            st.info("Prediction: Safe")
        st.caption("Based on URL text only. A Safe prediction can be wrong. The app does not verify the website.")
        with st.expander("How the prediction works"):
            st.write(f"Primary score {score:.3f}% · Threshold 50%")
            st.write("The model uses 16 lexical features. Scores at or above 50% predict Malicious. Lower scores predict Safe.")
            st.write(f"Structural score {second:.3f}% (comparison only). This model ignores the scheme and leading www.")
            st.caption("The primary model is sensitive to URL prefixes. Scores are not probabilities of harm.")
        with st.expander("Inspect the 16 inputs for each model"):
            for title, names, data in [("Original", LABELS, values), ("Structural", features_v4.LABELS, other)]:
                st.write(title)
                st.dataframe([{"Feature": k, "Value": v} for k, v in zip(names, data)], hide_index=True)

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
st.subheader("Primary model evaluation")
st.caption("90,034 test URLs with no shared hostnames across splits. Results may differ on new links.")
st.markdown("""|Actual class|Predicted Safe|Predicted Malicious|
|---|---:|---:|
|Benign|68,999|149|
|Malicious|162|20,724|""")
