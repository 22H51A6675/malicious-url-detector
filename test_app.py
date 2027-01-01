import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from API import validate, report
from features_v4 import extract_features, LABELS
from verify import examples


class Tests(unittest.TestCase):
    def test_validation(self):
        for entry in ["", "hello", "file:///tmp", "https://wrong host", "https://example.com:99999", "https://user:pass@example.com", "http://999.0.0.1"]:
            with self.assertRaises(ValueError):
                validate(entry)

    def test_features(self):
        self.assertEqual(len(LABELS), 16)
        self.assertEqual(extract_features(examples[0][0]), [10,0,0,0,0,0,0,1,0,0,6,0,0,9,0,0])

    def test_prefix_invariance(self):
        for host in ("example.com", "docs.python.org", "weather-tools.example.org"):
            for suffix in ("", "/", "/docs?q=1"):
                vectors = [extract_features(prefix + host + suffix)
                           for prefix in ("https://", "http://", "https://www.", "http://www.")]
                self.assertTrue(all(x == vectors[0] for x in vectors))

    @patch("API.get_prediction", side_effect=[0.952, 24.47, 98.513, 99.99])
    def test_interface(self, predict):
        app = AppTest.from_file("Main.py").run()
        for url in ["bad input", "https://example.com/?private=123", examples[-1][0]]:
            app.text_input[0].set_value(url)
            app.button[0].click().run()
            self.assertFalse(app.exception)
        self.assertIn("Flagged", app.error[0].value)
        data = report(app.session_state["history"])
        self.assertIn("0.95", data)
        self.assertNotIn("private", data)
        app.button[-1].click().run()
        self.assertFalse(app.session_state["history"])

    def test_saved_metrics(self):
        import json
        from pathlib import Path
        m = json.loads(Path("metrics.json").read_text())
        tn, fp, fn, tp = m["confusion_matrix_TN_FP_FN_TP"]
        self.assertEqual(tn + fp + fn + tp, 90034)
        self.assertAlmostEqual((tn + tp)/90034, m["accuracy_score"])
        self.assertAlmostEqual(tp/(tp+fp), m["precision_score"])
        self.assertAlmostEqual(tp/(tp+fn), m["recall_score"])
        self.assertAlmostEqual(2*tp/(2*tp+fp+fn), m["f1_score"])
        app = AppTest.from_file("Main.py").run()
        self.assertFalse(app.exception)

    def test_review(self):
        from decision import decide
        self.assertEqual(decide(99.94, 52.84), "Needs review")
        self.assertEqual(decide(50, 60), "Flagged")
        self.assertEqual(decide(49, 90), "Needs review")
        self.assertEqual(decide(49, 20), "Low score")

    def test_live_model_inputs(self):
        app = AppTest.from_file("Main.py", default_timeout=60).run()
        for url, label in [("https://chandra-malicious-url-detector.streamlit.app/", "Needs review"),
                           ("https://example.com", "Needs review"),
                           (examples[0][0], "Low score"), (examples[2][0], "Flagged")]:
            app.text_input[0].set_value(url)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["history"][0]["Prediction"], label)
