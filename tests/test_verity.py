import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from verity import datagen, features, model as modelmod
from verity.api import create_app
from verity.engine import Engine

_PIPE, _META = modelmod.train(per_class=150)
ENGINE = Engine(_PIPE, _META)


class FeatureTests(unittest.TestCase):
    def test_impersonation_and_shortener(self):
        ids = {s.id for s in features.analyze_signals("Verify at http://jazzcash-verify.xyz/login")}
        self.assertIn("impersonation", ids)
        self.assertIn("risky_tld", ids)
        ids = {s.id for s in features.analyze_signals("click bit.ly/abc123")}
        self.assertIn("short_url", ids)

    def test_official_domain_not_flagged(self):
        ids = {s.id for s in features.analyze_signals("Visit https://www.easypaisa.com.pk for info")}
        self.assertNotIn("impersonation", ids)

    def test_warning_about_otp_is_not_a_request(self):
        self.assertFalse(features._asks_for_secret("Never share your OTP with anyone."))
        self.assertTrue(features._asks_for_secret("Please share your OTP with me"))

    def test_language_detection(self):
        self.assertEqual(features.detect_language("Your order has shipped today"), "english")
        self.assertEqual(features.detect_language("Aap ka account band ho raha hai abhi verify karein"), "roman-urdu")
        self.assertEqual(features.detect_language("آپ کا اکاؤنٹ بند ہو جائے گا"), "urdu")

    def test_fusion_bounds(self):
        sig = [features.Signal("a", "a", 0.5), features.Signal("b", "b", 0.5)]
        self.assertAlmostEqual(features.fuse(0.0, sig), 0.75)
        self.assertEqual(features.fuse(1.0, sig), 1.0)


class DataTests(unittest.TestCase):
    def test_train_test_templates_disjoint(self):
        for label in datagen.LABELS:
            tr = set(datagen.split_templates(label, "train"))
            te = set(datagen.split_templates(label, "test"))
            self.assertTrue(te and tr)
            self.assertFalse(tr & te)

    def test_deterministic(self):
        self.assertEqual(datagen.generate(20, "train", 1), datagen.generate(20, "train", 1))


class ModelTests(unittest.TestCase):
    def test_metrics_reasonable_on_unseen_templates(self):
        m = _META["metrics"]["system"]  # full system: ML + forensic rules, as users experience it
        self.assertGreater(m["scam_recall"], 0.85)
        self.assertGreater(m["scam_precision"], 0.85)

    def test_obvious_scam_is_dangerous(self):
        r = ENGINE.analyze("Aap ka JazzCash account block ho jaye ga. Abhi verify karein http://jazzcash-verify.xyz/login")
        self.assertEqual(r["verdict"], "dangerous")
        self.assertEqual(r["category"], "account_phishing")

    def test_normal_message_is_safe(self):
        r = ENGINE.analyze("Assalam o alaikum, kal meeting 10 baje hai, please confirm kar dein.")
        self.assertEqual(r["verdict"], "safe")

    def test_real_otp_delivery_is_safe(self):
        r = ENGINE.analyze("Your OTP is 482913. Do not share it with anyone. - Meezan Bank")
        self.assertEqual(r["verdict"], "safe")

    def test_explanation_spans_match_text(self):
        text = "You won Rs 50,000! Claim now bit.ly/xyz123"
        r = ENGINE.analyze(text)
        for t in r["tokens"]:
            self.assertEqual(text[t["start"]:t["end"]], t["text"])

    def test_explanation_highlights_even_when_model_is_saturated(self):
        r = ENGINE.analyze("Aap ka JazzCash account block ho jaye ga. Abhi verify karein http://jazzcash-verify.xyz/login")
        impacts = [t["impact"] for t in r["tokens"]]
        self.assertTrue(any(i > 0.15 for i in impacts), "some word must be flagged as raising risk")
        self.assertLessEqual(max(map(abs, impacts)), 1.0)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            ENGINE.analyze("   ")

    def test_save_load_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            modelmod.save(_PIPE, _META, Path(d))
            modelmod.load(Path(d))
            (Path(d) / "model.joblib").write_bytes(b"tampered")
            with self.assertRaises(RuntimeError):
                modelmod.load(Path(d))


class RealisticBenchmarkTests(unittest.TestCase):
    """Regression guard: hand-written, real-style messages (see verity/realistic.py).

    The production model is trained once here. Normal messages must stay normal and
    scams must be flagged; if a future change breaks that, these tests fail.
    """

    @classmethod
    def setUpClass(cls):
        from verity import realistic
        cls.realistic = realistic
        pipe, meta = modelmod.train()
        cls.engine = Engine(pipe, meta)

    def _check(self, name):
        res = self.realistic.evaluate(self.engine, getattr(self.realistic, name))
        self.assertGreaterEqual(res["normal_stays_normal"], 0.95, f"{name}: normal messages flagged")
        self.assertGreaterEqual(res["scams_flagged"], 0.95, f"{name}: scams missed")

    def test_dev(self):
        self._check("DEV")

    def test_final(self):
        self._check("FINAL")

    def test_final2(self):
        self._check("FINAL2")

    def test_final3(self):
        self._check("FINAL3")

    def test_wifi_password_between_friends_is_not_a_scam(self):
        r = self.engine.analyze("Yaar WiFi ka password bata do, mera phone connect nahi ho raha")
        self.assertEqual(r["verdict"], "safe")

    def test_dont_share_warning_is_not_a_request(self):
        r = self.engine.analyze("Use code 481726 to verify your Foodpanda account. Don't share this with anyone.")
        self.assertEqual(r["verdict"], "safe")

    def test_bank_officer_asking_for_pin_is_dangerous(self):
        r = self.engine.analyze("Sir main Allied Bank se hun, apna ATM pin aur OTP abhi bata dein")
        self.assertEqual(r["verdict"], "dangerous")


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from verity import workflow
        cls.wf = workflow
        cls.result = workflow.run(per_class=80)

    def test_six_steps_are_named(self):
        self.assertEqual(self.wf.STEPS, ["Get data", "Pick X and y", "Split", "Scale", "Train", "Test"])

    def test_step1_table_has_expected_columns(self):
        df = self.wf.step1_get_data(per_class=30)
        self.assertEqual(list(df.columns), ["text", "label", "split"])
        self.assertEqual(set(df["split"]), {"train", "test"})

    def test_step2_x_and_y_align(self):
        df = self.wf.step1_get_data(per_class=30)
        X, y = self.wf.step2_pick_x_y(df)
        self.assertEqual(len(X), len(y))

    def test_step3_split_covers_every_row(self):
        df = self.wf.step1_get_data(per_class=30)
        Xtr, Xte, _, _ = self.wf.step3_split(df)["template"]
        self.assertEqual(len(Xtr) + len(Xte), len(df))

    def test_logistic_regression_beats_knn_and_baseline(self):
        by = {(r["model"], r["features"]): r["macro_f1"] for r in self.result["results"]}
        lr = by[("Logistic Regression", "TF-IDF")]
        self.assertGreater(lr, by[("KNN (k=5, cosine)", "TF-IDF")])
        self.assertGreater(lr, by[("Baseline (most frequent class)", "TF-IDF")])

    def test_random_split_is_inflated_by_leakage(self):
        template_acc = next(r["accuracy"] for r in self.result["results"]
                            if r["model"] == "Logistic Regression" and r["features"] == "TF-IDF")
        self.assertGreater(self.result["random_split"]["accuracy"], template_acc)

    def test_report_mentions_every_step(self):
        text = self.wf.report(self.result)
        for n in range(1, 7):
            self.assertIn(f"STEP {n}", text)

    def test_csv_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data.csv"
            a = self.wf.step1_get_data(per_class=20, csv_path=path)
            b = self.wf.step1_get_data(csv_path=path)  # loaded, not regenerated
            self.assertEqual(len(a), len(b))
            self.assertTrue(path.exists())


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        home = Path(cls.tmp.name)
        modelmod.save(_PIPE, _META, home / "model")
        cls.ctx = TestClient(create_app(home))
        cls.client = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)
        cls.tmp.cleanup()

    def test_health_and_dashboard(self):
        self.assertEqual(self.client.get("/api/health").json()["status"], "ok")
        self.assertIn("Verity AI", self.client.get("/").text)

    def test_analyze_feedback_stats_retrain(self):
        text = "Congratulations! You have won Rs 50,000. Claim now: bit.ly/3xK9pQ"
        r = self.client.post("/api/analyze", json={"text": text})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["verdict"], "dangerous")
        fb = self.client.post("/api/feedback", json={
            "text": text, "predicted": "prize_scam", "correct_label": "prize_scam"})
        self.assertEqual(fb.status_code, 200)
        self.assertEqual(self.client.get("/api/stats").json()["total_analyses"], 1)
        rt = self.client.post("/api/retrain").json()
        self.assertEqual(rt["feedback_used"], 1)

    def test_stats_reset_keeps_feedback(self):
        self.client.post("/api/analyze", json={"text": "kal milte hain bhai"})
        self.client.post("/api/feedback", json={
            "text": "kal milte hain bhai", "predicted": "legit", "correct_label": "legit"})
        self.assertGreaterEqual(self.client.post("/api/stats/reset").json()["cleared"], 1)
        s = self.client.get("/api/stats").json()
        self.assertEqual(s["total_analyses"], 0)
        self.assertGreaterEqual(s["feedback"]["total"], 1)

    def test_validation(self):
        self.assertEqual(self.client.post("/api/analyze", json={"text": ""}).status_code, 422)
        self.assertEqual(self.client.post("/api/feedback", json={
            "text": "x", "predicted": "legit", "correct_label": "bogus"}).status_code, 422)

    def test_batch(self):
        r = self.client.post("/api/analyze/batch", json={"texts": ["hello bhai kal milte hain", "win Rs 100000 claim bit.ly/a1b2c3"]})
        self.assertEqual(len(r.json()["results"]), 2)

    def test_api_key_enforced(self):
        import os
        os.environ["VERITY_API_KEY"] = "secret"
        try:
            self.assertEqual(self.client.post("/api/analyze", json={"text": "hi"}).status_code, 401)
            ok = self.client.post("/api/analyze", json={"text": "hi there"}, headers={"X-API-Key": "secret"})
            self.assertEqual(ok.status_code, 200)
        finally:
            del os.environ["VERITY_API_KEY"]


if __name__ == "__main__":
    unittest.main()
