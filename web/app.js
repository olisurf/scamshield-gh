(() => {
  const $ = (s) => document.querySelector(s);
  const msg = $("#msg"), sender = $("#sender"), result = $("#result");
  let rules = null, model = null;

  const ready = Promise.all([
    fetch("rules.json?v=2").then((r) => r.json()),
    fetch("model.json?v=2").then((r) => r.json()),
  ]).then(([r, m]) => { rules = r; model = m; });

  const EXAMPLES = [
    { text: "Hello please I mistakenly sent GHS 450 to your MoMo number. Kindly send it back to 0241234567. The money is for my mother's hospital bill. God bless you", sender: "0241234567" },
    { text: "Congratulations!!! Your number has won GHS 20,000 in the MTN Customer Appreciation Promo. Pay a processing fee of GHS 150 to 0551234567 to receive your prize", sender: "0551234567" },
    { text: "MTN MoMo: Dear customer, your wallet will be blocked today due to incomplete registration. Call our agent on 0209876543 and give them your PIN and the code you receive", sender: "" },
    { text: "Charley the DCIT lecture has been moved to NNB2 at 10am. See you there", sender: "" },
  ];

  const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // merge overlapping highlight spans, then wrap them in <mark>
  function highlight(text, spans) {
    const merged = [];
    spans.slice().sort((a, b) => a[0] - b[0]).forEach(([a, b]) => {
      const last = merged[merged.length - 1];
      if (last && a <= last[1]) last[1] = Math.max(last[1], b); else merged.push([a, b]);
    });
    let out = "", i = 0;
    for (const [a, b] of merged) { out += esc(text.slice(i, a)) + "<mark>" + esc(text.slice(a, b)) + "</mark>"; i = b; }
    return out + esc(text.slice(i));
  }

  const COPY = {
    scam: { icon: "!", title: "Likely a scam", sub: "This message uses tricks common in MoMo scams. Don't reply or send money." },
    suspicious: { icon: "?", title: "Be careful", sub: "Some warning signs. Confirm with the person or company using a number you already trust." },
    safe: { icon: "✓", title: "No warning signs found", sub: "Nothing scam-like stood out, but stay alert if money or codes are involved." },
  };

  async function run() {
    const text = msg.value.trim();
    if (!text) { msg.focus(); return; }
    await ready;
    const r = window.ScamShield.check(text, rules, model, sender.value.trim() || null);
    const c = COPY[r.verdict];
    const v = $("#verdict");
    v.className = "verdict " + r.verdict;
    $("#vIcon").textContent = c.icon;
    $("#vTitle").textContent = c.title;
    $("#vSub").textContent = c.sub;
    $("#meterBar").style.width = Math.max(4, Math.round(r.risk * 100)) + "%";
    const allSpans = r.signals.flatMap((s) => s.spans);
    $("#marked").innerHTML = highlight(text, allSpans);
    $("#marked").parentElement.hidden = allSpans.length === 0;
    $("#reasons").innerHTML = r.signals.map((s, i) => `
      <div class="reason">
        <span class="n">${i + 1}</span>
        <h3>${esc(s.label)}</h3>
        <p>${esc(s.why)}</p>
        <p class="adv"><b>What to do:</b> ${esc(s.advice)}</p>
      </div>`).join("");
    document.querySelector(".tips").hidden = r.verdict === "safe";
    result.hidden = false;
    result.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  $("#checkBtn").addEventListener("click", run);
  msg.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) run(); });
  $("#clearBtn").addEventListener("click", () => { msg.value = ""; sender.value = ""; result.hidden = true; msg.focus(); });
  document.querySelectorAll("[data-example]").forEach((b) => b.addEventListener("click", () => {
    const ex = EXAMPLES[+b.dataset.example];
    msg.value = ex.text; sender.value = ex.sender; run();
  }));
})();
