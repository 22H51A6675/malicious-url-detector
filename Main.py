from datetime import datetime, timezone
import streamlit as st
from decision import decide
import features_v4
from API import MODEL
from API import validate, LABELS, get_prediction, report, extract_features

st.set_page_config(page_title="Malicious URL Detector", page_icon="🔎")
st.caption("URL ANALYSIS   /   TWO MODEL CHECKS")
st.title("Malicious URL Detector")
st.write("Inspect URL patterns without visiting the website.")
state = st.session_state
if state.get("version") != 4:
    state.pop("result", None)
    state.history = []
    state.version = 4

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
            label = decide(score, second)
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
        if label == "Needs review":
            st.warning("Needs review · The results are inconclusive. Verify the destination independently before opening.")
        elif label == "Flagged":
            st.error("Flagged · Both models raised concerns. Avoid opening this link.")
        else:
            st.info("Low score · This link could still be unsafe.")
        st.caption("Both checks use URL text only. Neither verifies the website or estimates the probability of harm.")
        with st.expander("Compare model scores and decision rules"):
            st.write(f"Original model {score:.3f}% · Structural model {second:.3f}%")
            st.write("The original model is sensitive to prefixes such as www. The second model ignores the scheme and leading www.")
            st.write("Flagged requires an original score of at least 50% and a structural score of at least 60%. Otherwise an original score of 50% or a structural score of 90% triggers review. Remaining results are low score.")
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
st.subheader("Decision breakdown")
st.caption("Development audit · 90,034 previously held-out URLs. Decision rules were adjusted after inspecting this set. Independent validation is pending.")
st.markdown("""|Actual class|Low score|Needs review|Flagged|
|---|---:|---:|---:|
|Benign|68,237|866|45|
|Malicious|121|5,710|15,055|""")
st.caption("Review is an unresolved warning. A low score missed 121 malicious examples.")
