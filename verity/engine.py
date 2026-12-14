"""Inference engine: ML probability + forensic signals + word-level explanation."""
from __future__ import annotations

import re

import numpy as np

from . import features

SAFE_BELOW = 0.35
DANGEROUS_FROM = 0.70
MAX_EXPLAIN_TOKENS = 150

ADVICE = {
    "legit": (
        "No scam pattern found. Still, never share OTP/PIN with anyone.",
        "Koi scam pattern nahi mila. Phir bhi OTP/PIN kisi ko na batayein.",
    ),
    "prize_scam": (
        "Fake prize/relief scam. Real prizes never ask for fees or CNIC by SMS. Do not click or call back.",
        "Yeh jhoota inaam/imdad ka scam hai. Asli inaam ke liye fees ya CNIC SMS par nahi manga jata. Link na kholein, call na karein.",
    ),
    "account_phishing": (
        "Phishing attempt. Never log in through links in messages; open the official app yourself.",
        "Yeh phishing hai. Message ke link se login na karein, khud official app kholein.",
    ),
    "otp_fraud": (
        "Social-engineering fraud. No bank or wallet ever asks for your OTP/PIN. Hang up and call the official helpline.",
        "Yeh fraud call/message hai. Koi bank ya wallet OTP/PIN nahi mangta. Call kaat dein aur official helpline par call karein.",
    ),
    "job_scam": (
        "Job scam. Genuine employers never charge registration or security fees.",
        "Job scam hai. Asli idare registration ya security fee nahi lete.",
    ),
    "investment_scam": (
        "Investment scam. 'Guaranteed' or 'double money' returns are always fraud.",
        "Investment scam hai. 'Guaranteed' ya 'paisa double' wale wade hamesha dhoka hote hain.",
    ),
}
SUSPICIOUS_ADVICE = (
    "Treat with caution. Verify through the official app or helpline before acting.",
    "Ehtiyat karein. Koi action lene se pehle official app ya helpline se tasdeeq karein.",
)


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def verdict_for(risk: float) -> str:
    if risk < SAFE_BELOW:
        return "safe"
    if risk < DANGEROUS_FROM:
        return "suspicious"
    return "dangerous"


class Engine:
    def __init__(self, pipeline, metadata: dict):
        self.pipe = pipeline
        self.meta = metadata
        self.classes = list(pipeline.classes_)
        self.legit_idx = self.classes.index("legit")

    # -- model helpers -----------------------------------------------------
    def _scam_probs(self, texts: list[str]) -> np.ndarray:
        proba = self.pipe.predict_proba(texts)
        return 1.0 - proba[:, self.legit_idx]

    def _explain(self, text: str, base_risk: float) -> list[dict]:
        """Occlusion: how much does the scam risk drop when a word is removed?"""
        spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
        spans = spans[:MAX_EXPLAIN_TOKENS]
        if not spans:
            return []
        variants = [(text[:s] + " " + text[e:]) for s, e in spans]
        risks = self._scam_probs(variants)
        # Work in log-odds: a model that is 99.9% sure barely moves in probability
        # when one word is removed, but its log-odds still show which words matter.
        impacts = _logit(base_risk) - _logit(risks)
        peak = float(np.max(np.abs(impacts)))
        scale = peak if peak > 0.05 else 1.0  # all-neutral message -> nothing highlighted
        return [
            {"text": text[s:e], "start": s, "end": e,
             "impact": round(float(i) / scale if peak > 0.05 else 0.0, 3)}
            for (s, e), i in zip(spans, impacts)
        ]

    # -- public API --------------------------------------------------------
    def analyze(self, text: str, explain: bool = True) -> dict:
        text = (text or "").strip()
        if not text:
            raise ValueError("text must not be empty")
        proba = self.pipe.predict_proba([text])[0]
        probs = {c: float(p) for c, p in zip(self.classes, proba)}
        ml_risk = 1.0 - probs["legit"]
        signals = features.analyze_signals(text)
        risk = features.fuse(ml_risk, signals)
        verdict = verdict_for(risk)

        scam_probs = {c: p for c, p in probs.items() if c != "legit"}
        category = max(scam_probs, key=scam_probs.get) if verdict != "safe" else "legit"
        advice = (SUSPICIOUS_ADVICE if verdict == "suspicious" else ADVICE[category])

        result = {
            "verdict": verdict,
            "risk": round(risk, 4),
            "ml_risk": round(ml_risk, 4),
            "category": category,
            "category_probabilities": {c: round(p, 4) for c, p in probs.items()},
            "language": features.detect_language(text),
            "signals": [s.to_dict() for s in signals],
            "urls": features.extract_urls(text),
            "advice": {"en": advice[0], "roman_urdu": advice[1]},
            "model_version": self.meta.get("version"),
        }
        if explain:
            result["tokens"] = self._explain(text, ml_risk)
        return result
