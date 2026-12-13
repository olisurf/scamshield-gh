"""Tests for the ScamShield GH engine: rules, model, verdicts and Python/JavaScript parity."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scamshield import engine  # noqa: E402

RULES = engine.load_rules()
MODEL = engine.load_model()

SCAMS = [
    "Hello please I mistakenly sent GHS 450 to your MoMo number. Kindly send it back to 0241234567. God bless you",
    "MTN MoMo: your wallet will be blocked today. Reply with your MoMo PIN to keep it active",
    "Congratulations! Your number has won GHS 20,000 in the MTN Christmas Promo. Call 0551234567 to claim your prize",
    "Your loan of GHS 8000 has been approved. Send insurance fee of GHS 200 to 0209876543 to release the funds",
    "Mum it's me, I lost my phone, this is my new number. Please send me GHS 500 urgently, don't call",
    "NCA ALERT: Your SIM will be blocked in 24 hours. Verify your Ghana Card at http://ghanacard-update.xyz",
    "Double your money in 48 hours! Guaranteed profit. Send GHS 500 to 0541112222 to start",
]
SAFE = [
    "Charley I'll be at JQB by 2, wait for me",
    "Your verification code is 482913. Do not share this code with anyone.",
    "MTN: Enjoy more data this weekend. Dial *138# to buy bundles.",
    "Payment for GHS 30.00 to ADWOA SARPONG was successful. Current Balance: GHS 862.30.",
    "Daddy please I need GHS 150 for my hostel fees this week",
    "The DCIT lecture has been moved to NNB2 at 10am",
    # a real business advert with links (reported as a false alarm)
    "Are you looking for a hostel?\nVisit https://swyftstay.com to\ndiscover hostels around your university and find your stay!\n"
    "Get to know us https://www.instagram.com/swyftstay/\nSwyftstay - Your Next Stay Starts Here!",
    "Kofi's Barbershop: we have moved to Madina. See prices at https://kofisbarbers.com and book on https://www.instagram.com/kofisbarbers",
]


@pytest.mark.parametrize("text", SCAMS)
def test_known_scams_are_caught(text):
    assert engine.check(text, RULES, MODEL)["verdict"] == "scam"


@pytest.mark.parametrize("text", SAFE)
def test_normal_messages_are_not_scams(text):
    assert engine.check(text, RULES, MODEL)["verdict"] == "safe"


def test_signals_point_at_the_exact_words():
    text = "Please share the OTP sent to your phone with our agent"
    res = engine.check(text, RULES, MODEL)
    pin = next(s for s in res["signals"] if s["id"] == "asks_pin_otp")
    a, b = pin["spans"][0]
    assert "otp" in text[a:b].lower()


def test_brand_name_alone_is_not_suspicious():
    assert engine.check("MTN customer care is open on Saturday", RULES, MODEL)["verdict"] == "safe"


def test_receipt_from_a_phone_number_is_flagged():
    receipt = "Payment received for GHS 450 from KOFI BOATENG. Current Balance: GHS 512.40. Transaction ID: 51234567890"
    assert engine.check(receipt, RULES, MODEL, sender="MobileMoney")["verdict"] != "scam"
    flagged = engine.check(receipt, RULES, MODEL, sender="024 123 4567")
    assert flagged["verdict"] == "scam"
    assert flagged["signals"][0]["id"] == "receipt_from_phone"


def test_empty_and_huge_input_are_handled():
    assert engine.check("", RULES, MODEL)["verdict"] == "safe"
    assert engine.check("a" * 100000, RULES, MODEL)["verdict"] in {"safe", "suspicious", "scam"}


def test_rules_compile_in_python():
    import re
    for group in ("rules", "safe_signals"):
        for r in RULES[group]:
            for p in r["patterns"]:
                re.compile(p, re.I)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_engine_gives_identical_results():
    """The JavaScript engine (web/scamshield.js) must agree with Python on every message."""
    texts = SCAMS + SAFE + [
        "Payment received for GHS 450 from KOFI BOATENG. Current Balance: GHS 512.40",
        "Visit bit.ly/abc123 to claim your reward before midnight",
    ]
    cases = [{"text": t, "sender": s} for t in texts for s in (None, "0241234567")]
    script = f"""
      const fs = require('fs'); const S = require({json.dumps(str(ROOT / 'web' / 'scamshield.js'))});
      const rules = JSON.parse(fs.readFileSync({json.dumps(str(ROOT / 'web' / 'rules.json'))}, 'utf8'));
      const model = JSON.parse(fs.readFileSync({json.dumps(str(ROOT / 'web' / 'model.json'))}, 'utf8'));
      const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
      process.stdout.write(JSON.stringify(cases.map(c => S.check(c.text, rules, model, c.sender))));
    """
    out = subprocess.run(["node", "-e", script], input=json.dumps(cases), capture_output=True, text=True, encoding="utf-8", check=True)
    js = json.loads(out.stdout)
    for case, j in zip(cases, js):
        p = engine.check(case["text"], RULES, MODEL, sender=case["sender"])
        assert j["verdict"] == p["verdict"], case
        assert abs(j["risk"] - p["risk"]) <= 0.002, case
        assert [s["id"] for s in j["signals"]] == [s["id"] for s in p["signals"]], case
        assert [s["spans"] for s in j["signals"]] == [[list(x) for x in s["spans"]] for s in p["signals"]], case
