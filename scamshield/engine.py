"""ScamShield GH engine: text normalisation, rule matching, the model and the combined verdict.

The same logic is implemented in web/scamshield.js so the browser gives identical results.
Keep the two in step; tests/test_parity.py checks they agree.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES_PATH = ROOT / "web" / "rules.json"
MODEL_PATH = ROOT / "web" / "model.json"

MAX_CHARS = 2000

# ---------------------------------------------------------------- normalisation
_URL = re.compile(r"(https?://\S+|\b(?:bit\.ly|tinyurl\.com|cutt\.ly|rb\.gy|t\.co|is\.gd|goo\.gl)/\S+|www\.\S+)", re.I)
_PHONE = re.compile(r"(?:\+?233|0)\s?\d{2}\s?\d{3}\s?\d{4}")
_MONEY = re.compile(r"(?:ghs|ghc|gh₵|₵|cedis?)\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?(?:ghs|ghc|cedis?)", re.I)
_NUM = re.compile(r"\d+")
_TOKEN = re.compile(r"[a-z_]{2,}")


def normalise(text: str) -> str:
    t = text.lower()
    t = _URL.sub(" xurlx ", t)
    t = _PHONE.sub(" xphonex ", t)
    t = _MONEY.sub(" xmoneyx ", t)
    t = _NUM.sub(" xnumx ", t)
    return t


def tokens(text: str) -> list[str]:
    toks = _TOKEN.findall(normalise(text))
    return toks + [f"{a} {b}" for a, b in zip(toks, toks[1:])]


# ---------------------------------------------------------------- rules
@dataclass
class Signal:
    id: str
    label: str
    weight: float
    why: str = ""
    advice: str = ""
    spans: list[tuple[int, int]] = field(default_factory=list)


def load_rules(path: Path = RULES_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def match_rules(text: str, rules: dict) -> tuple[list[Signal], list[Signal]]:
    found, safe = [], []
    for group, out in (("rules", found), ("safe_signals", safe)):
        for r in rules.get(group, []):
            spans = []
            for p in r["patterns"]:
                for m in re.finditer(p, text, flags=re.I):
                    if m.end() > m.start():
                        spans.append((m.start(), m.end()))
            if spans:
                out.append(Signal(r["id"], r["label"], r["weight"], r.get("why", ""), r.get("advice", ""), sorted(spans)))
    return found, safe


# ---------------------------------------------------------------- model
def load_model(path: Path = MODEL_PATH) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def model_probability(text: str, model: dict) -> float:
    """Logistic regression over L2-normalised TF-IDF features (sublinear tf), matching scikit-learn."""
    vocab, idf, coef = model["vocab"], model["idf"], model["coef"]
    counts: dict[int, int] = {}
    for tok in tokens(text):
        j = vocab.get(tok)
        if j is not None:
            counts[j] = counts.get(j, 0) + 1
    feats = {j: (1.0 + math.log(c)) * idf[j] for j, c in counts.items()}
    norm = math.sqrt(sum(v * v for v in feats.values())) or 1.0
    z = model["intercept"] + sum(coef[j] * v / norm for j, v in feats.items())
    return 1.0 / (1.0 + math.exp(-z))


# ---------------------------------------------------------------- verdict
SCAM_AT, SUSPICIOUS_AT = 0.7, 0.4
MODEL_ONLY_AT = 0.8  # model confidence needed to warn when no rule fired


_RECEIPT = re.compile(r"\b(payment received|cash in received|you have received|transaction id|trans id|current balance)\b", re.I)
_SENDER_PHONE = re.compile(r"^\s*(?:\+?233|0)[\d\s-]{8,13}\s*$")


def sender_signal(text: str, sender: str | None) -> Signal | None:
    """A MoMo-style receipt that arrived from a personal phone number is a forgery."""
    if not sender or not _SENDER_PHONE.match(sender):
        return None
    spans = [(m.start(), m.end()) for m in _RECEIPT.finditer(text)]
    if not spans:
        return None
    return Signal("receipt_from_phone", "Receipt sent from a personal number", 0.8,
                  "Real MoMo receipts come from your network's official sender (like \"MobileMoney\"), never from a personal phone number.",
                  "This receipt is fake. Check your real balance with your network's official short code and ignore any request to send money back.",
                  spans)


def check(text: str, rules: dict | None = None, model: dict | None = None, sender: str | None = None) -> dict:
    text = (text or "")[:MAX_CHARS]
    rules = rules or load_rules()
    model = model if model is not None else load_model()
    signals, safe = match_rules(text, rules)
    safe_ids = {s.id for s in safe}
    cancels = {r["id"]: set(r.get("cancelled_by", [])) for r in rules.get("rules", [])}
    signals = [s for s in signals if not (cancels.get(s.id, set()) & safe_ids)]
    ss = sender_signal(text, sender)
    if ss:
        signals.append(ss)
    p_model = model_probability(text, model) if model and text.strip() else 0.0

    # Combine independent signals: risk = 1 - (1 - p_model) * prod(1 - w)
    keep = 1.0 - p_model
    for s in signals:
        keep *= 1.0 - s.weight
    risk = 1.0 - keep
    for s in safe:
        risk *= 1.0 - s.weight
    # one weak signal (e.g. just a brand name) must not make a message "suspicious" by itself
    strong = [s for s in signals if s.weight >= 0.4]
    # With no scam trick found, the model alone (trained partly on adverts labelled spam) must be very
    # sure even to say "be careful", and can never say "scam". Stops ordinary adverts with links being flagged.
    if not strong:
        risk = min(risk, SUSPICIOUS_AT - 0.01 if p_model < MODEL_ONLY_AT else SCAM_AT - 0.01)

    verdict = "scam" if risk >= SCAM_AT else "suspicious" if risk >= SUSPICIOUS_AT else "safe"
    return {
        "verdict": verdict,
        "risk": round(risk, 3),
        "model_probability": round(p_model, 3),
        "signals": [
            {"id": s.id, "label": s.label, "why": s.why, "advice": s.advice, "spans": s.spans}
            for s in sorted(signals, key=lambda s: -s.weight)
        ],
        "safe_signals": [{"id": s.id, "label": s.label, "spans": s.spans} for s in safe],
    }
