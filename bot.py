import os, json, requests, yfinance as yf, pandas as pd
from datetime import datetime
from auswertung import update_history, add_signal_to_history, build_report
from ui import send_btn, ack_callback, menu_buttons, buy_buttons, sell_buttons

MAX_TRADES, POS_EUR, COOLDOWN, STATE_FILE = 5, 150.0, 7, "trades.json"
TOKEN, CHAT_ID = os.environ.get("TELEGRAM_TOKEN"), str(os.environ.get("TELEGRAM_CHAT_ID"))
TG = "https://api.telegram." + "org/bot" + str(TOKEN)
FX = {"EUR": 1.0}

MARKETS = {
    "DAX": ("^GDAXI", ["SAP.DE","SIE.DE","ALV.DE","DTE.DE","AIR.DE","MBG.DE","BMW.DE","BAS.DE","IFX.DE","MUV2.DE","ADS.DE","DHL.DE","RHM.DE","DB1.DE","VOW3.DE","BAYN.DE","EON.DE","RWE.DE","HEN3.DE","MRK.DE","MTX.DE","SHL.DE","SY1.DE","ZAL.DE"]),
    "EU": ("^STOXX50E", ["ASML.AS","MC.PA","OR.PA","TTE.PA","SAN.PA","SU.PA","AI.PA","RMS.PA","IBE.MC","ITX.MC","ISP.MI","ENEL.MI","ADYEN.AS","INGA.AS","NOVO-B.CO","NESN.SW","ROG.SW","NOVN.SW"]),
    "UK": ("^FTSE", ["AZN.L","SHEL.L","HSBA.L","ULVR.L","BP.L","GSK.L","RIO.L","REL.L","DGE.L","BATS.L","NG.L","LLOY.L","BARC.L","RR.L","BA.L","EXPN.L"]),
    "US": ("^GSPC", ["AAPL","MSFT","NVDA","AMZN","GOOGL","META","TSLA","AVGO","LLY","JPM","V","UNH","XOM","MA","COST","HD","PG","JNJ","NFLX","CRM","AMD","ADBE","PEP","KO","TMO","LIN","ACN","MCD","CSCO","ABT","ORCL","INTU","QCOM","TXN","AMGN","CAT"])
}

def fx(c):
    if not c or c == "EUR": return 1.0
    if c not in FX:
        try: FX[c] = (fx("GBP") / 100.0) if c == "GBp" else float(yf.Ticker(f"{c}EUR=X").fast_info["last_price"])
        except Exception: FX[c] = 1.0
    return FX[c]

def eur(t):
    fi = yf.Ticker(t).fast_info
    p, c = float(fi["last_price"]), fi.get("currency", "EUR")
    return p * fx("GBp" if t.endswith(".L") and c == "GBP" and p > 100 else c)

def do_buy(st, t, p, s, sl):
    if len(st["open"]) >= MAX_TRADES:
        send_btn(TG, CHAT_ID, f"⚠️ *Depot voll ({MAX_TRADES}/{MAX_TRADES})!*", menu_buttons())
    else:
        st["open"][t] = {"entry": p, "strat": s, "sl": sl, "be": False, "tp": False, "sl_hit": False}
        send_btn(TG, CHAT_ID, f"✅ *Gespeichert:* `{t}`\n• Kauf: *{p:.2f} €* | Stop: *{sl:.2f} €*\n• Belegt: *{len(st['open'])}/{MAX_TRADES}*", sell_buttons(t))

def do_sell(st, t):
    if t in st["open"]:
        del st["open"][t]
        send_btn(TG, CHAT_ID, f"🚪 *Geschlossen:* `{t}` | Frei: *{MAX_TRADES - len(st['open'])}/{MAX_TRADES}*", menu_buttons())

def send_status(st):
    if not st["open"]:
        send_btn(TG, CHAT_ID, f"📊 *Depot-Status:* 0/{MAX_TRADES} Plätzen belegt.", menu_buttons())
        return
    lines, btns = [f"📊 *Aktive Trades ({len(st['open'])}/{MAX_TRADES}):*"], []
    for t, i in st["open"].items():
        try:
            c = eur(t)
            lines.append(f"• *{t}* [{i['strat']}]: {i['entry']:.2f} € → *{c:.2f} €* (*{((c-i['entry'])/i['entry'])*100:+.1f}%*)")
        except Exception:
            lines.append(f"• *{t}*: Kauf {i['entry']:.2f} €")
        btns.append([{"text": f"🚪 {t} schließen", "callback_data": f"SELL|{t}"}])
    btns.append([{"text": "📈 Auswertung", "callback_data": "CMD|REPORT"}])
    send_btn(TG, CHAT_ID, "\n".join(lines), btns)

def run():
    st = json.load(open(STATE_FILE)) if os.path.exists(STATE_FILE) else {"open": {}, "sent": {}, "hist": [], "upd": 0}
    st.setdefault("open", st.pop("open_trades", {}))
    st.setdefault("sent", st.pop("sent_signals", {}))
    update_history(st, eur)

    try: res = requests.get(f"{TG}/getUpdates", params={"offset": st.get("upd", 0) + 1}, timeout=10).json().get("result", [])
    except Exception: res = []
    for item in res:
        st["upd"] = item["update_id"]
        if "callback_query" in item:
            cb = item["callback_query"]
            if str(cb.get("from", {}).get("id")) != CHAT_ID: continue
            ack_callback(TG, cb["id"])
            d = cb.get("data", "").split("|")
            if d[0] == "BUY" and len(d) == 5: do_buy(st, d[1], float(d[2]), d[3], float(d[4]))
            elif d[0] == "SELL" and len(d) == 2: do_sell(st, d[1])
            elif d[0] == "CMD" and d[1] == "STATUS": send_status(st)
            elif d[0] == "CMD" and d[1] == "REPORT": send_btn(TG, CHAT_ID, build_report(st), menu_buttons())
            continue
        msg = item.get("message", {})
        if str(msg.get("chat", {}).get("id")) != CHAT_ID: continue
        pts = msg.get("text", "").strip().split()
        if not pts: continue
        cmd = pts[0].lower()
        if cmd == "/kauf" and len(pts) >= 3:
            p, s = float(pts[2].replace(",", ".")), (pts[3].upper() if len(pts) >= 4 else "B")
            do_buy(st, pts[1].upper(), p, s, float(pts[4].replace(",", ".")) if len(pts) >= 5 else (p * 0.94 if s == "B" else p * 0.92))
        elif cmd == "/verkauf" and len(pts) >= 2: do_sell(st, pts[1].upper())
        elif cmd == "/status": send_status(st)
        elif cmd == "/auswertung": send_btn(TG, CHAT_ID, build_report(st), menu_buttons())

    for t, i in list(st["open"].items()):
        try:
            c, entry, sl = eur(t), i["entry"], i.get("sl", i["entry"] * 0.92)
            pct = ((c - entry) / entry) * 100
            if c <= sl and not i.get("sl_hit"):
                send_btn(TG, CHAT_ID, f"🛑 *STOP-LOSS ERREICHT!*\n*{t}*: *{c:.2f} €* (Stop: {sl:.2f} € | *{pct:+.1f}%*)", sell_buttons(t))
                i["sl_hit"] = True
            elif pct >= (14.0 if i["strat"] == "B" else 22.0) and not i.get("tp"):
                send_btn(TG, CHAT_ID, f"💰 *GEWINNMITNAHME!*\n*{t}*: *{c:.2f} €* (*{pct:+.1f}%*)", sell_buttons(t))
                i["tp"] = True
            elif pct >= (7.0 if i["strat"] == "B" else 10.0) and not i.get("be"):
                send_btn(TG, CHAT_ID, f"🛡️ *STOP NACHZIEHEN (Break-Even)*\n*{t}*: *{c:.2f} €* (*{pct:+.1f}%*)\n👉 Stop im Broker auf *{entry:.2f} €* setzen!", sell_buttons(t))
                i["be"], i["sl"] = True, entry
        except Exception: pass

    today = datetime.now().strftime("%Y-%m-%d")
    if len(st["open"]) < MAX_TRADES:
        for m_name, (idx, tickers) in MARKETS.items():
            try:
                ih = yf.Ticker(idx).history(period="6mo")["Close"]
                green = ih.iloc[-1] > ih.rolling(50).mean().iloc[-1]
            except Exception: green = True
            for t in tickers:
                if t in st["open"] or (t in st["sent"] and (datetime.now() - datetime.strptime(st["sent"][t], "%Y-%m-%d")).days < COOLDOWN): continue
                try:
                    tk = yf.Ticker(t)
                    h = tk.history(period="1y")
                    if len(h) < 210: continue
                    cl, hi, lo, vo = h["Close"], h["High"], h["Low"], h["Volume"]
                    cur_r = float(cl.iloc[-1])
                    s20, s50, s150, s200 = cl.rolling(20).mean().iloc[-1], cl.rolling(50).mean().iloc[-1], cl.rolling(150).mean().iloc[-1], cl.rolling(200).mean().iloc[-1]
                    atr_r = float(pd.concat([hi-lo, (hi-cl.shift()).abs(), (lo-cl.shift()).abs()], axis=1).max(axis=1).rolling(14).mean().iloc[-1])
                    cal = getattr(tk, "calendar", {})
                    if isinstance(cal, dict) and cal.get("Earnings Date") and 0 <= (pd.to_datetime(cal["Earnings Date"][0]).tz_localize(None) - datetime.now()).days <= 5: continue
                    inf = tk.info
                    name, cc = inf.get("longName") or inf.get("shortName") or t, inf.get("currency", "EUR")
                    rate = fx("GBp" if t.endswith(".L") and cc == "GBP" and cur_r > 100 else cc)
                    cur, atr, free, sh = cur_r * rate, atr_r * rate, MAX_TRADES - len(st["open"]), POS_EUR / (cur_r * rate)

                    if green and cur_r > s50 > s150 > s200 and s200 > cl.rolling(200).mean().iloc[-21] and cur_r >= hi.iloc[-51:-1].max() and vo.iloc[-1] >= 1.5 * vo.iloc[-21:-1].mean():
                        sl, tp = cur - 2.0 * atr, cur * 1.14
                        sl_pct = ((sl - cur) / cur) * 100
                        send_btn(TG, CHAT_ID, f"🔔 *KAUFSIGNAL: STRATEGIE B (Breakout)*\n*{name}* (`{t}`) | {m_name}\n\n💶 *Order (Euro / Gettex):*\n• Kurs: *{cur:.2f} €* | Betrag: *{POS_EUR:.2f} €* (ca. {sh:.2f} Stk)\n• Stop-Loss ({sl_pct:.1f}%): *{sl:.2f} €* (*{POS_EUR*(sl_pct/100):+.2f} €*)\n• Ziel (+14.0%): *{tp:.2f} €* (*+{POS_EUR*0.14:.2f} €*)\n\n🛡️ Break-Even ab {cur*1.07:.2f} € | Frei: *{free}/{MAX_TRADES}*", buy_buttons(t, cur, "B", sl))
                        st["sent"][t] = today
                        add_signal_to_history(st, t, "B", cur, sl, tp, today)
                        continue
                    drop = ((cur_r - hi.max()) / hi.max()) * 100
                    if -35.0 <= drop <= -15.0 and cur_r > s20:
                        roe, rev, tpe, fpe = inf.get("returnOnEquity", 0) or 0, inf.get("revenueGrowth", 0) or 0, inf.get("trailingPE", 0) or 0, inf.get("forwardPE", 0) or 0
                        if roe >= 0.15 and rev > 0 and tpe > 0 and 0 < fpe <= tpe * 0.85:
                            sl, tp = cur * 0.92, cur * 1.22
                            send_btn(TG, CHAT_ID, f"💎 *KAUFSIGNAL: STRATEGIE C (Qualität)*\n*{name}* (`{t}`) | {m_name}\n\n💶 *Order (Euro / Gettex):*\n• Kurs: *{cur:.2f} €* ({drop:.1f}% unter Hoch)\n• Betrag: *{POS_EUR:.2f} €* (ca. {sh:.2f} Stk)\n• Stop-Loss (-8.0%): *{sl:.2f} €* (*{-POS_EUR*0.08:+.2f} €*)\n• Ziel (+22.0%): *{tp:.2f} €* (*+{POS_EUR*0.22:.2f} €*)\n\n📊 ROE: *{roe*100:.1f}%* | BE ab {cur*1.10:.2f} € | Frei: *{free}/{MAX_TRADES}*", buy_buttons(t, cur, "C", sl))
                            st["sent"][t] = today
                            add_signal_to_history(st, t, "C", cur, sl, tp, today)
                except Exception: pass
    json.dump(st, open(STATE_FILE, "w"), indent=2)

if __name__ == "__main__":
    run()




