def update_history(st, eur_fn, pos_eur=150.0, fee=1.0):
    st.setdefault("hist", [])
    fee_pct = ((2 * fee) / pos_eur) * 100
    for h in st["hist"]:
        if h["status"] == "OPEN":
            try:
                c = eur_fn(h["t"])
                h["last_pct"] = ((c - h["entry"]) / h["entry"]) * 100 - fee_pct
                if c >= h["tp"]:
                    h["status"], h["res_pct"] = "WIN", ((h["tp"] - h["entry"]) / h["entry"]) * 100 - fee_pct
                elif c <= h["sl"]:
                    h["status"], h["res_pct"] = "LOSS", ((h["sl"] - h["entry"]) / h["entry"]) * 100 - fee_pct
            except Exception:
                pass

def add_signal_to_history(st, ticker, strat, entry, sl, tp, date_str):
    st.setdefault("hist", [])
    st["hist"].append({"t": ticker, "s": strat, "entry": entry, "sl": sl, "tp": tp, "date": date_str, "status": "OPEN", "last_pct": 0.0})

def build_report(st, pos_eur=150.0):
    hist = st.get("hist", [])
    if not hist:
        return "📈 *Netto-Auswertung:* Noch keine neuen Signale erfasst."
    w = [x for x in hist if x["status"] == "WIN"]
    l = [x for x in hist if x["status"] == "LOSS"]
    o = [x for x in hist if x["status"] == "OPEN"]
    cl = w + l
    wr = (len(w) / len(cl) * 100) if cl else 0.0
    net_eur = sum(pos_eur * (x["res_pct"] / 100) for x in cl)
    txt = f"📈 *NETTO-AUSWERTUNG ({len(hist)} Signale)*\n*(inkl. 2,00 € Gebühren je Trade)*\n\n• ✅ WIN: *{len(w)}* | 🛑 LOSS: *{len(l)}* | ⏳ Offen: *{len(o)}*\n• 🎯 Quote: *{wr:.1f} %* | Netto: *{net_eur:+.2f} €*\n"
    for x in hist[-8:]:
        pn = x["res_pct"] if x["status"] != "OPEN" else x.get("last_pct", 0.0)
        ico = "✅" if x["status"] == "WIN" else ("🛑" if x["status"] == "LOSS" else "⏳")
        txt += f"\n{ico} `{x['t']}` [{x['s']}]: *{pn:+.1f} %* ({x['date']})"
    return txt
