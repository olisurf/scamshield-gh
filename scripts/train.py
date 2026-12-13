"""Train the ScamShield GH text model, evaluate it honestly, and export it for the browser.

Data:
  data/raw/SMSSpamCollection  UCI SMS Spam Collection (Almeida & Hidalgo, 2011), CC BY 4.0
  data/gh_messages.csv        synthetic Ghana-specific messages (scripts/build_gh_dataset.py)
  data/contributed.csv        optional: real, anonymised messages people forward (same columns)

Outputs:
  web/model.json              vocabulary, idf weights and coefficients (used by web/scamshield.js and engine.py)
  reports/metrics.json/.md    evaluation results

Run:  python scripts/train.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scamshield import engine  # noqa: E402

RAW = ROOT / "data" / "raw" / "SMSSpamCollection"
GH = ROOT / "data" / "gh_messages.csv"
CONTRIB = ROOT / "data" / "contributed.csv"


def load() -> pd.DataFrame:
    uci = pd.read_csv(RAW, sep="\t", header=None, names=["label", "text"], quoting=3, encoding="utf-8")
    uci["label"] = uci["label"].map({"spam": "scam", "ham": "ham"})
    uci["template"] = "uci"
    uci["source"] = "uci"
    parts = [uci, pd.read_csv(GH)]
    if CONTRIB.exists():
        parts.append(pd.read_csv(CONTRIB).assign(source="contributed", template="contributed"))
    df = pd.concat(parts, ignore_index=True).dropna(subset=["text"])
    df["y"] = (df["label"] == "scam").astype(int)
    return df


def make_model():
    vec = TfidfVectorizer(analyzer=engine.tokens, sublinear_tf=True, min_df=2, max_features=9000, norm="l2")
    clf = LogisticRegression(C=4.0, class_weight="balanced", max_iter=2000)
    return vec, clf


def fit(df):
    vec, clf = make_model()
    X = vec.fit_transform(df["text"])
    clf.fit(X, df["y"])
    return vec, clf


def prf(y, p):
    pr, rc, f1, _ = precision_recall_fscore_support(y, p, average="binary", zero_division=0)
    return {"precision": round(float(pr), 3), "recall": round(float(rc), 3), "f1": round(float(f1), 3), "n": int(len(y))}


def export(vec, clf):
    vocab = {t: int(i) for t, i in vec.vocabulary_.items()}
    return {
        "format": "scamshield-logreg-v1",
        "vocab": vocab,
        "idf": [round(float(v), 6) for v in vec.idf_],
        "coef": [round(float(v), 6) for v in clf.coef_[0]],
        "intercept": round(float(clf.intercept_[0]), 6),
    }


def main():
    df = load()
    rules = engine.load_rules()
    report = {"data": {k: int(v) for k, v in df.groupby(["source", "label"]).size().items().__iter__()} if False else {}}
    report["data"] = {f"{s}/{l}": int(n) for (s, l), n in df.groupby(["source", "label"]).size().items()}

    # 1) Standard test: hold out 20% of the UCI messages (stratified), train on the rest + all GH data
    uci = df[df.source == "uci"]
    tr_idx, te_idx = train_test_split(uci.index, test_size=0.2, stratify=uci["y"], random_state=7)
    train = pd.concat([df.loc[tr_idx], df[df.source != "uci"]])
    vec, clf = fit(train)
    p = clf.predict(vec.transform(df.loc[te_idx, "text"]))
    report["uci_holdout_model"] = prf(df.loc[te_idx, "y"], p)

    # 2) Hard test: leave one Ghana TEMPLATE out at a time (unseen scam/ham types)
    gh = df[df.source == "synthetic-gh"]
    preds_model, preds_combined, ys, per_template = [], [], [], {}
    for tid in sorted(gh["template"].unique()):
        held = gh[gh.template == tid]
        vec_t, clf_t = fit(df.drop(held.index))
        exported = export(vec_t, clf_t)
        pm = clf_t.predict(vec_t.transform(held["text"]))
        pc = [1 if engine.check(t, rules, exported)["verdict"] == "scam" else 0 for t in held["text"]]
        preds_model += list(pm)
        preds_combined += pc
        ys += list(held["y"])
        lab = held["label"].iloc[0]
        rate = float(np.mean(pc))
        per_template[tid] = {"label": lab, "n": int(len(held)),
                             ("caught" if lab == "scam" else "false_alarm"): round(rate, 3)}
    report["gh_leave_template_out_model_only"] = prf(np.array(ys), np.array(preds_model))
    report["gh_leave_template_out_rules_plus_model"] = prf(np.array(ys), np.array(preds_combined))
    report["gh_per_template_rules_plus_model"] = per_template

    # 3) Final model on everything
    vec, clf = fit(df)
    model = export(vec, clf)
    (ROOT / "web" / "model.json").write_text(json.dumps(model, separators=(",", ":")), encoding="utf-8")
    report["model"] = {"features": len(model["vocab"]), "bytes": (ROOT / "web" / "model.json").stat().st_size}

    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["# ScamShield GH evaluation", "",
             "| Test | Precision | Recall | F1 | n |", "|---|---|---|---|---|"]
    for k in ("uci_holdout_model", "gh_leave_template_out_model_only", "gh_leave_template_out_rules_plus_model"):
        m = report[k]
        lines.append(f"| {k} | {m['precision']} | {m['recall']} | {m['f1']} | {m['n']} |")
    lines += ["", "## Ghana templates held out one at a time (rules + model)", "", "| Template | Type | n | Result |", "|---|---|---|---|"]
    for tid, m in per_template.items():
        res = f"caught {m['caught']:.0%}" if "caught" in m else f"false alarms {m['false_alarm']:.0%}"
        lines.append(f"| {tid} | {m['label']} | {m['n']} | {res} |")
    (out / "metrics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("\n", report["data"], report["model"])


if __name__ == "__main__":
    main()
