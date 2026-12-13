/* ScamShield GH engine for the browser (and Node, for tests).
   Mirrors scamshield/engine.py exactly: same normalisation, rules, model maths and thresholds.
   Everything runs locally: the message never leaves the device. */
(function (root) {
  "use strict";

  const MAX_CHARS = 2000;
  const SCAM_AT = 0.7;
  const SUSPICIOUS_AT = 0.4;
  const MODEL_ONLY_AT = 0.8;

  const URL_RE = /(https?:\/\/\S+|\b(?:bit\.ly|tinyurl\.com|cutt\.ly|rb\.gy|t\.co|is\.gd|goo\.gl)\/\S+|www\.\S+)/gi;
  const PHONE_RE = /(?:\+?233|0)\s?\d{2}\s?\d{3}\s?\d{4}/g;
  const MONEY_RE = /(?:ghs|ghc|gh₵|₵|cedis?)\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?(?:ghs|ghc|cedis?)/gi;
  const NUM_RE = /\d+/g;
  const TOKEN_RE = /[a-z_]{2,}/g;
  const RECEIPT_RE = /\b(payment received|cash in received|you have received|transaction id|trans id|current balance)\b/gi;
  const SENDER_PHONE_RE = /^\s*(?:\+?233|0)[\d\s-]{8,13}\s*$/;

  function normalise(text) {
    return text.toLowerCase()
      .replace(URL_RE, " xurlx ")
      .replace(PHONE_RE, " xphonex ")
      .replace(MONEY_RE, " xmoneyx ")
      .replace(NUM_RE, " xnumx ");
  }

  function tokens(text) {
    const toks = normalise(text).match(TOKEN_RE) || [];
    const out = toks.slice();
    for (let i = 0; i + 1 < toks.length; i++) out.push(toks[i] + " " + toks[i + 1]);
    return out;
  }

  function findSpans(text, pattern) {
    const re = pattern instanceof RegExp ? new RegExp(pattern.source, "gi") : new RegExp(pattern, "gi");
    const spans = [];
    let m;
    while ((m = re.exec(text)) !== null) {
      if (m[0].length === 0) { re.lastIndex++; continue; }
      spans.push([m.index, m.index + m[0].length]);
    }
    return spans;
  }

  function matchRules(text, rules) {
    const found = [], safe = [];
    for (const [group, out] of [["rules", found], ["safe_signals", safe]]) {
      for (const r of rules[group] || []) {
        let spans = [];
        for (const p of r.patterns) spans = spans.concat(findSpans(text, p));
        if (spans.length) {
          spans.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
          out.push({ id: r.id, label: r.label, weight: r.weight, why: r.why || "", advice: r.advice || "", spans });
        }
      }
    }
    return [found, safe];
  }

  function modelProbability(text, model) {
    const counts = new Map();
    for (const t of tokens(text)) {
      const j = model.vocab[t];
      if (j !== undefined) counts.set(j, (counts.get(j) || 0) + 1);
    }
    let norm = 0;
    const feats = [];
    for (const [j, c] of counts) {
      const v = (1 + Math.log(c)) * model.idf[j];
      feats.push([j, v]);
      norm += v * v;
    }
    norm = Math.sqrt(norm) || 1;
    let z = model.intercept;
    for (const [j, v] of feats) z += model.coef[j] * v / norm;
    return 1 / (1 + Math.exp(-z));
  }

  function senderSignal(text, sender) {
    if (!sender || !SENDER_PHONE_RE.test(sender)) return null;
    const spans = findSpans(text, RECEIPT_RE);
    if (!spans.length) return null;
    return {
      id: "receipt_from_phone", label: "Receipt sent from a personal number", weight: 0.8,
      why: "Real MoMo receipts come from your network's official sender (like \"MobileMoney\"), never from a personal phone number.",
      advice: "This receipt is fake. Check your real balance with your network's official short code and ignore any request to send money back.",
      spans,
    };
  }

  const round3 = (x) => Math.round(x * 1000) / 1000;

  function check(text, rules, model, sender) {
    text = (text || "").slice(0, MAX_CHARS);
    let [signals, safe] = matchRules(text, rules);
    const safeIds = new Set(safe.map((s) => s.id));
    const cancels = {};
    for (const r of rules.rules || []) cancels[r.id] = r.cancelled_by || [];
    signals = signals.filter((s) => !(cancels[s.id] || []).some((id) => safeIds.has(id)));
    const ss = senderSignal(text, sender);
    if (ss) signals.push(ss);
    const pModel = model && text.trim() ? modelProbability(text, model) : 0;

    let keep = 1 - pModel;
    for (const s of signals) keep *= 1 - s.weight;
    let risk = 1 - keep;
    for (const s of safe) risk *= 1 - s.weight;
    const strong = signals.filter((s) => s.weight >= 0.4);
    // With no scam trick found, the model alone (trained partly on adverts labelled spam) must be very
    // sure even to say "be careful", and can never say "scam". Stops ordinary adverts with links being flagged.
    if (!strong.length) risk = Math.min(risk, pModel < MODEL_ONLY_AT ? SUSPICIOUS_AT - 0.01 : SCAM_AT - 0.01);

    const verdict = risk >= SCAM_AT ? "scam" : risk >= SUSPICIOUS_AT ? "suspicious" : "safe";
    return {
      verdict,
      risk: round3(risk),
      model_probability: round3(pModel),
      signals: signals.slice().sort((a, b) => b.weight - a.weight)
        .map((s) => ({ id: s.id, label: s.label, why: s.why, advice: s.advice, spans: s.spans })),
      safe_signals: safe.map((s) => ({ id: s.id, label: s.label, spans: s.spans })),
    };
  }

  const api = { check, normalise, tokens, modelProbability, MAX_CHARS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ScamShield = api;
})(typeof window !== "undefined" ? window : globalThis);
