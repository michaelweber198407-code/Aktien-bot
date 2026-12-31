def msg_buy_ok(t, p, s, sl, be_net, tp, used, max_t):
    return (
        f"✅ *Order bestätigt:* `{t}` [{s}]\n"
        f"• Echter Kaufkurs: *{p:.2f} €*\n"
        f"• Stop-Loss setzen auf: *{sl:.2f} €*\n"
        f"• Netto-Break-Even (inkl. 2€ Geb.): *{be_net:.2f} €*\n"
        f"• Gewinnziel: *{tp:.2f} €* | Belegt: *{used}/{max_t}*\n"
        f"👉 Schließen mit: `/verkauf {t}`"
    )

def msg_sig_b(name, t, m_name, rsl, cur, pos, sh, sl_pct, sl, tp, fee, sec, free, max_t):
    return (
        f"🔔 *KAUFSIGNAL: STRATEGIE B (Breakout)*\n"
        f"*{name}* (`{t}`) | {m_name} | RSL: *{rsl:.2f}*\n\n"
        f"💶 *Order (Euro / Gettex):*\n"
        f"• Kurs: *{cur:.2f} €* | Betrag: *{pos:.2f} €* (ca. {sh:.2f} Stk)\n"
        f"• Stop-Loss (-{sl_pct*100:.1f}%): *{sl:.2f} €* (*{-pos*sl_pct:+.2f} €*)\n"
        f"• Ziel (+14.0%): *{tp:.2f} €* (*+{pos*0.14 - 2*fee:+.2f} €* netto)\n\n"
        f"🛡️ Sektor: {sec} | Frei: *{free}/{max_t}*\n"
        f"👉 *Bei Kauf kopieren & echten Kaufpreis eintragen:*\n"
        f"`/kauf {t} KAUFPREIS B`"
    )

def msg_sig_c(name, t, m_name, rsi, fibo, sec, cur, drop, pos, sh, sl, tp, fee, roe, free, max_t):
    return (
        f"💎 *KAUFSIGNAL: STRATEGIE C (Qualität)*\n"
        f"*{name}* (`{t}`) | {m_name} | RSI: *{rsi:.0f}*\n"
        f"📌 {fibo} | Sektor: {sec}\n\n"
        f"💶 *Order (Euro / Gettex):*\n"
        f"• Kurs: *{cur:.2f} €* ({drop:.1f}% unter Hoch)\n"
        f"• Betrag: *{pos:.2f} €* (ca. {sh:.2f} Stk)\n"
        f"• Stop-Loss (-8.0%): *{sl:.2f} €* (*{-pos*0.08:+.2f} €*)\n"
        f"• Ziel (+22.0%): *{tp:.2f} €* (*+{pos*0.22 - 2*fee:+.2f} €* netto)\n\n"
        f"📊 ROE: *{roe*100:.1f}%* | Frei: *{free}/{max_t}*\n"
        f"👉 *Bei Kauf kopieren & echten Kaufpreis eintragen:*\n"
        f"`/kauf {t} KAUFPREIS C`"
    )

def msg_sig_d(name, t, m_name, cur, drop, dy, pr, roe, pe, rsi):
    return (
        f"💰 *DIVIDENDEN-CHANCE (Langfrist-Depot)*\n"
        f"*{name}* (`{t}`) | {m_name} | RSI: *{rsi:.0f}*\n\n"
        f"📊 *Qualitäts- & Dividenden-Check:*\n"
        f"• Kurs: *{cur:.2f} €* ({drop:.1f}% unter 52W-Hoch)\n"
        f"• Dividendenrendite: *{dy:.2f} %* | Payout: *{pr:.0f} %*\n"
        f"• Eigenkapitalrendite (ROE): *{roe:.1f} %* | KGV: *{pe:.1f}*\n"
        f"• Free Cashflow: *Positiv / Geprüft* (Belegt keinen Swing-Platz)\n\n"
        f"👉 *Bei Langfrist-Kauf kopieren & echten Kurs eintragen:*\n"
        f"`/kauf_div {t} KAUFPREIS`"
    )
