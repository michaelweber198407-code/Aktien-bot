def update_history(st, eur_fn):
    st.setdefault("hist", [])
    for h in st["hist"]:
        if h["status"] == "OPEN":
            try:
                c = eur_fn(h["t"])
                h["last_pct"] = ((c - h["entry"]) / h["entry"]) * 100
                if c >= h["tp"]:
                    h["status"], h["res_pct"] = "WIN", ((h["tp"] - h["entry"]) / h["entry"]) * 100
                elif c <= h["sl"]:
                    h["status"], h["res_pct"] = "LOSS", ((h["sl"] - h["entry"]) / h["entry"]) * 100
            except Exception:
                pass

def add_signal_to_history(st, ticker, strat, entry, sl, tp, date_str):
    st.setdefault("hist", [])
    st["hist"].append({
        "t": ticker, "s": strat, "entry": entry,
        "sl": sl, "tp": tp, "date": date_str,
        "status": "OPEN", "last_pct": 0.0
    })

def build_report(st):
    hist = st.get("hist", [])
    if not hist:
        return "📈 *Auswertung:* Noch keine neuen Signale erfasst."
    w = [x for x in hist if x["status"] == "WIN"]
    l = [x for x in hist if x["status"] == "LOSS"]
    o = [x for x in hist if x["status"] == "OPEN"]
    cl = w + l
    wr = (len(w) / len(cl) * 100) if cl else 0.0
    avg = (sum(x["res_pct"] for x in cl) / len(cl)) if cl else 0.0
    txt = (
        f"📈 *SIGNAL-AUSWERTUNG ({len(hist)} Empfehlungen)*\n\n"
        f"• ✅ Ziel (WIN): *{len(w)}* | 🛑 Stop (LOSS): *{len(l)}* | ⏳ Offen: *{len(o)}*\n"
        f"• 🎯 Quote: *{wr:.1f} %* (Ø *{avg:+.1f} %*)\n"
    )
    for x in hist[-8:]:
        pn = x["res_pct"] if x["status"] != "OPEN" else x.get("last_pct", 0.0)
        ico = "✅" if x["status"] == "WIN" else ("🛑" if x["status"] == "LOSS" else "⏳")
        txt += f"\n{ico} `{x['t']}` [{x['s']}]: *{pn:+.1f} %* ({x['date']})"
    return txt
