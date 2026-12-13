# ScamShield GH

**Is this MoMo message a scam?** Paste a suspicious SMS or WhatsApp message and ScamShield tells you whether it looks like one of the scams common in Ghana: "sent by mistake" pleas, fake receipts, PIN and code theft, fake promos, upfront fees, SIM and Ghana Card threats, and "new number" emergencies. It highlights the exact words that gave it away and explains what to do.

**Private by design:** the whole check runs in your browser. The message is never uploaded or stored.

## How it works

Two independent detectors are combined:

1. **Rule engine** (`web/rules.json`): 12 hand-written warning signs, each with a weight, a plain-English reason and advice. Rules record the character spans they matched, so the app can highlight them.
2. **Text model**: logistic regression on TF-IDF word and word-pair features, after normalising phone numbers, amounts, links and numbers into placeholder tokens (so `GHS 450` and `GH₵1,200` look the same to the model).

The scores are combined as independent evidence:

```
risk = 1 - (1 - p_model) * Π (1 - weight_of_each_rule_that_fired)
```

Safe signals (such as "never share this code") reduce the risk, and one weak signal on its own (such as just a brand name) can't make a message "suspicious". If no scam trick is found at all, the model on its own needs to be very confident (80%+) even to say "be careful", and can never say "scam": the public training data labels ordinary adverts as spam, so without this, any business advert with a link was flagged. There is also a **sender check**: a MoMo-style receipt that arrived from a personal phone number is flagged as fake.

The same engine exists twice, in Python (`scamshield/engine.py`, used for training and evaluation) and JavaScript (`web/scamshield.js`, used by the site). A test runs both on the same messages and fails if they disagree in verdict, risk or highlighted spans.

## Data

| Source | Messages | Notes |
|---|---|---|
| [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) (Almeida & Hidalgo, 2011) | 5,574 | Real SMS, spam/ham labelled. CC BY 4.0 |
| Ghana examples (`scripts/build_gh_dataset.py`) | 748 | **Synthetic**, generated from 17 templates based on publicly described Ghanaian scam patterns and everyday messages |
| Contributions (`data/contributed.csv`) | 0 so far | Real, anonymised messages people forward |

The Ghana examples are synthetic, so they can't prove the model works on real scams. That's why the most important next step is collecting real, anonymised messages.

## Results

```
python scripts/train.py
```

| Test | Precision | Recall | F1 |
|---|---|---|---|
| UCI messages, 20% held out (model only) | 0.973 | 0.960 | 0.966 |
| Ghana templates held out one at a time (model only) | 0.745 | 0.910 | 0.819 |
| Ghana templates held out one at a time (rules + model) | 1.000 | 0.974 | 0.987 |

The leave-one-template-out test is the honest one: the model never sees that type of message during training, so it can't just memorise rewordings. Full per-template results are in `reports/metrics.md`.

**Known weaknesses:**

- Genuine MoMo receipts look almost exactly like fake ones; what gives a fake away is *who sent it*. Without the sender field, 26% of fake receipts are missed. Filling it in ("MobileMoney" or a personal number) is what makes receipts reliable.
- Business adverts: a real advert (a hostel listing with links) was reported as a false alarm. It's now a regression test, normal adverts were added to the Ghana data, and the model-only rule above stops it. The model on its own is weaker (F1 0.819) because adverts and scams share words; the rules do the heavy lifting.

## Run it

```bash
python -m venv .venv
.venv/Scripts/pip install scikit-learn pandas pytest   # Windows; use .venv/bin/pip elsewhere
python scripts/build_gh_dataset.py                    # rebuild the Ghana examples
python scripts/train.py                               # train, evaluate, write web/model.json
python -m pytest                                      # 21 tests, incl. Python/JS parity
cd web && python -m http.server 8000                  # open http://localhost:8000
```

## Contributing real messages

Real scam messages make ScamShield much better. Before sharing one, remove names and replace phone numbers with `0240000000`. Add it to `data/contributed.csv` with columns `text,label` (`scam` or `ham`).

## Disclaimer

ScamShield is a guide, not a guarantee. A message can look safe and still be a scam. When money is involved, always confirm using a number you already trust.

---

Built by [Prince Theophilus Sarfo](https://olisurf.github.io).
