import os, json, yfinance as yf, pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo
from auswertung import update_history, add_signal_to_history
from ui import send_btn
from filter import can_trade_market, is_macro_safe, ex_div_days, check_strat_b, check_strat_c, check_strat_d
from texte import msg_sig_b, msg_sig_c, msg_sig_d
from maerkte import MARKETS
from befehle import handle_telegram, check_all_positions

MAX_TRADES, POS_EUR, ORDER_FEE, COOLDOWN, STATE_FILE = 5, 150.0, 1.0, 7, "trades.json"
TOKEN, CHAT_ID = os.environ.get("TELEGRAM_TOKEN"), str(os.environ.get("TELEGRAM_CHAT_ID"))
TG, FX = "https://api.telegram." + "org/bot" + str(TOKEN), {"EUR": 1.0}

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

def run():
    now_de = datetime.now(ZoneInfo("Europe/Berlin"))
    today = now_de.strftime("%Y-%m-%d")
    st = json.load(open(STATE_FILE)) if os.path.exists(STATE_FILE) else {"open": {}, "sent": {}, "hist": [], "div_open": {}, "div_sent": {}, "upd": 0}
    for k, d in [("open", {}), ("sent", {}), ("hist", []), ("div_open", {}), ("div_sent", {})]: st.setdefault(k, d)

    update_history(st, eur, POS_EUR, ORDER_FEE)
    handle_telegram(st, TG, CHAT_ID, today, eur, MAX_TRADES, POS_EUR, ORDER_FEE)
    check_all_positions(st, TG, CHAT_ID, now_de, today, eur, POS_EUR)

    macro_ok, sec_counts = is_macro_safe(), {}
    for i in st["open"].values(): sec_counts[i.get("sector", "Other")] = sec_counts.get(i.get("sector", "Other"), 0) + 1

    for m_name, (idx, tickers) in MARKETS.items():
        if not can_trade_market(m_name): continue
        try:
            ih = yf.Ticker(idx).history(period="6mo")["Close"]
            green, idx_p60 = ih.iloc[-1] > ih.rolling(50).mean().iloc[-1], ih.iloc[-1] / ih.iloc[-60]
        except Exception: green, idx_p60 = True, 1.0
        for t in tickers:
            try:
                tk = yf.Ticker(t); h = tk.history(period="1y")
                if len(h) < 210: continue
                cl, hi, lo, vo = h["Close"], h["High"], h["Low"], h["Volume"]
                cur_r = float(cl.iloc[-1]); inf = tk.info
                name, cc, sec = inf.get("longName") or inf.get("shortName") or t, inf.get("currency", "EUR"), inf.get("sector", "Other")
                rate = fx("GBp" if t.endswith(".L") and cc == "GBP" and cur_r > 100 else cc)
                cur, free, sh = cur_r * rate, MAX_TRADES - len(st["open"]), POS_EUR / (cur_r * rate)

                if t not in st["div_open"] and (t not in st["div_sent"] or (now_de.date() - datetime.strptime(st["div_sent"][t], "%Y-%m-%d").date()).days >= 30):
                    ok_d, dy, pr, roe_d, pe_d, drop_d, rsi_d = check_strat_d(cur_r, cl, hi, inf)
                    if ok_d: send_btn(TG, CHAT_ID, msg_sig_d(name, t, m_name, cur, drop_d, dy, pr, roe_d, pe_d, rsi_d)); st["div_sent"][t] = today

                if len(st["open"]) >= MAX_TRADES or t in st["open"] or sec_counts.get(sec, 0) >= 2: continue
                if t in st["sent"] and (now_de.date() - datetime.strptime(st["sent"][t], "%Y-%m-%d").date()).days < COOLDOWN: continue
                ex_d = ex_div_days(inf)
                if ex_d is not None and 0 <= ex_d <= 3: continue
                cal = getattr(tk, "calendar", {})
                if isinstance(cal, dict) and cal.get("Earnings Date") and 0 <= (pd.to_datetime(cal["Earnings Date"][0]).tz_localize(None) - datetime.now()).days <= 5: continue

                atr_r = float(pd.concat([hi-lo, (hi-cl.shift()).abs(), (lo-cl.shift()).abs()], axis=1).max(axis=1).rolling(14).mean().iloc[-1])
                ok_b, rsl, sl_pct = check_strat_b(cur_r, cl, hi, vo, atr_r, green, macro_ok, idx_p60)
                if ok_b:
                    sl, tp = cur * (1.0 - sl_pct), cur * 1.14
                    send_btn(TG, CHAT_ID, msg_sig_b(name, t, m_name, rsl, cur, POS_EUR, sh, sl_pct, sl, tp, ORDER_FEE, sec, free, MAX_TRADES))
                    st["sent"][t] = today
                    st.setdefault("sig_meta", {})[t] = {"sl_pct": sl_pct, "sector": sec}
                    add_signal_to_history(st, t, "B", cur, sl, tp, today)
                    continue
                ok_c, drop, rsi_now, roe, fibo_lbl = check_strat_c(cur_r, cl, hi, lo, inf)
                if ok_c:
                    sl, tp = cur * 0.92, cur * 1.22
                    send_btn(TG, CHAT_ID, msg_sig_c(name, t, m_name, rsi_now, fibo_lbl, sec, cur, drop, POS_EUR, sh, sl, tp, ORDER_FEE, roe, free, MAX_TRADES))
                    st["sent"][t] = today
                    st.setdefault("sig_meta", {})[t] = {"sl_pct": 0.08, "sector": sec}
                    add_signal_to_history(st, t, "C", cur, sl, tp, today)
            except Exception: pass
    json.dump(st, open(STATE_FILE, "w"), indent=2)

if __name__ == "__main__":
    run()
