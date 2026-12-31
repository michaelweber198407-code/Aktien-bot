import yfinance as yf
from filter import calc_rsi

def eval_div_stock(t, entry, eur_fn):
    tk = yf.Ticker(t)
    inf = tk.info
    h = tk.history(period="6mo")
    c = eur_fn(t)
    pct = ((c - entry) / entry) * 100
    pr = (inf.get("payoutRatio") or 0) * 100
    roe = (inf.get("returnOnEquity") or 0) * 100
    pe = inf.get("trailingPE") or 0
    sec = inf.get("sector", "Other")
    fcf = inf.get("freeCashflow")
    fcf_bad = False if sec == "Financial Services" else (fcf is not None and fcf < 0)
    rsi_now = float(calc_rsi(h["Close"], 14).iloc[-1]) if len(h) >= 20 else 50.0

    if fcf_bad or pr > 85.0 or (roe > 0 and roe < 8.0) or (pe > 30.0 and pct > 60.0):
        reason = "FCF negativ / Payout > 85%" if (fcf_bad or pr > 85.0) else "Extrem teuer / ROE schwach"
        return "RED", f"🔴 *VERKAUFS-CHECK:* `{t}` ({pct:+.1f}%)\n• Grund: {reason}\n👉 Prüfen / Schließen: `/verkauf_div {t}`", c, pct
    if pct <= -10.0 and rsi_now < 35.0 and pr < 75.0 and roe >= 12.0:
        return "GREEN", f"🟢 *NACHKAUF-CHANCE:* `{t}` ({pct:+.1f}%)\n• Kurs: *{c:.2f} €* | RSI: *{rsi_now:.0f}* | Payout: {pr:.0f}%\n👉 Nachkauf-Schnitt aktualisieren: `/kauf_div {t} NEUER_SCHNITT`", c, pct
    return "YELLOW", f"🟡 *{t}:* {entry:.2f} € → *{c:.2f} €* (*{pct:+.1f}%*) | Payout: {pr:.0f}%", c, pct

def build_div_report(st, eur_fn):
    divs = st.get("div_open", {})
    if not divs:
        return "💰 *Langfrist-Dividenden-Depot:* Noch keine Aktien gespeichert.\nNutze `/kauf_div TICKER KAUFPREIS` bei einem Dividenden-Signal."
    lines = [f"💰 *LANGFRIST-DIVIDENDEN ({len(divs)} Aktien):*\n"]
    for t, info in divs.items():
        try:
            _, line, _, _ = eval_div_stock(t, info["entry"], eur_fn)
            lines.append(line)
        except Exception:
            lines.append(f"🟡 *{t}:* Kauf {info['entry']:.2f} €")
    lines.append("\n👉 Entfernen mit: `/verkauf_div TICKER`")
    return "\n".join(lines)
