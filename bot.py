import os
import json
import requests
import yfinance as yf
import pandas as pd
from datetime import datetime

MAX_TRADES = 5
POSITION_SIZE_EUR = 150.0
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = str(os.environ.get("TELEGRAM_CHAT_ID"))
STATE_FILE = "trades.json"
TG_BASE = "https://api.telegram." + "org/bot"

MARKETS = {
    "DAX": ("^GDAXI", ["SAP.DE", "SIE.DE", "ALV.DE", "DTE.DE", "AIR.DE", "MBG.DE", "BMW.DE", "BAS.DE", "IFX.DE", "MUV2.DE", "ADS.DE", "DHL.DE", "RHM.DE", "DB1.DE", "VOW3.DE", "BAYN.DE", "EON.DE", "RWE.DE", "HEN3.DE", "MRK.DE", "MTX.DE", "SHL.DE", "SY1.DE", "ZAL.DE"]),
    "EU": ("^STOXX50E", ["ASML.AS", "MC.PA", "OR.PA", "TTE.PA", "SAN.PA", "SU.PA", "AI.PA", "RMS.PA", "IBE.MC", "ITX.MC", "ISP.MI", "ENEL.MI", "ADYEN.AS", "INGA.AS", "NOVO-B.CO", "NESN.SW", "ROG.SW", "NOVN.SW"]),
    "UK": ("^FTSE", ["AZN.L", "SHEL.L", "HSBA.L", "ULVR.L", "BP.L", "GSK.L", "RIO.L", "REL.L", "DGE.L", "BATS.L", "NG.L", "LLOY.L", "BARC.L", "RR.L", "BA.L", "EXPN.L"]),
    "US": ("^GSPC", ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "LLY", "JPM", "V", "UNH", "XOM", "MA", "COST", "HD", "PG", "JNJ", "NFLX", "CRM", "AMD", "ADBE", "PEP", "KO", "TMO", "LIN", "ACN", "MCD", "CSCO", "ABT", "ORCL", "INTU", "QCOM", "TXN", "AMGN", "CAT"])
}

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {"open_trades": {}, "sent_signals": {}, "last_update_id": 0}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def send_msg(text):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = TG_BASE + TELEGRAM_TOKEN + "/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": text})

def handle_commands(state):
    if not TELEGRAM_TOKEN:
        return state
    url = TG_BASE + TELEGRAM_TOKEN + "/getUpdates"
    try:
        res = requests.get(url, params={"offset": state.get("last_update_id", 0) + 1}, timeout=10).json()
    except Exception:
        return state
    for item in res.get("result", []):
        state["last_update_id"] = item["update_id"]
        msg = item.get("message", {})
        if str(msg.get("chat", {}).get("id")) != TELEGRAM_CHAT_ID:
            continue
        parts = msg.get("text", "").strip().split()
        if not parts:
            continue
        cmd = parts[0].lower()
        if cmd == "/kauf" and len(parts) >= 3:
            t = parts[1].upper()
            try:
                p = float(parts[2].replace(",", "."))
                s = parts[3].upper() if len(parts) >= 4 else "B"
                if len(state["open_trades"]) >= MAX_TRADES:
                    send_msg(f"Depot voll ({MAX_TRADES}/{MAX_TRADES})! Erst /verkauf TICKER senden.")
                else:
                    state["open_trades"][t] = {"entry": p, "strat": s, "be": False, "tp": False}
                    send_msg(f"Gespeichert: {t} zu {p:.2f} (Strat {s}). Belegt: {len(state['open_trades'])}/{MAX_TRADES}")
            except ValueError:
                send_msg("Fehler. Beispiel: /kauf SAP.DE 242.50")
        elif cmd == "/verkauf" and len(parts) >= 2:
            t = parts[1].upper()
            if t in state["open_trades"]:
                del state["open_trades"][t]
                send_msg(f"Geschlossen: {t}. Frei: {MAX_TRADES - len(state['open_trades'])}/{MAX_TRADES}")
        elif cmd == "/status":
            tr = state["open_trades"]
            if not tr:
                send_msg(f"Status: 0/{MAX_TRADES} Plätzen belegt.")
            else:
                lines = [f"Aktive Trades ({len(tr)}/{MAX_TRADES}):"]
                for t, i in tr.items():
                    try:
                        c = yf.Ticker(t).fast_info["last_price"]
                        pct = ((c - i["entry"]) / i["entry"]) * 100
                        lines.append(f"{t} (Strat {i['strat']}): Kauf {i['entry']:.2f} -> Aktuell {c:.2f} ({pct:+.1f}%)")
                    except Exception:
                        lines.append(f"{t}: Kauf {i['entry']:.2f}")
                send_msg("\n".join(lines))
    return state

def check_trades(state):
    for t, i in list(state["open_trades"].items()):
        try:
            c = yf.Ticker(t).fast_info["last_price"]
            pct = ((c - i["entry"]) / i["entry"]) * 100
            be_lim = 7.0 if i["strat"] == "B" else 10.0
            tp_lim = 14.0 if i["strat"] == "B" else 22.0
            if pct >= tp_lim and not i["tp"]:
                send_msg(f"GEWINNMITNAHME: {t} hat {pct:+.1f}% erreicht (Kurs {c:.2f}). Im Broker verkaufen und /verkauf {t} senden!")
                i["tp"] = True
            elif pct >= be_lim and not i["be"]:
                send_msg(f"STOP-LOSS NACHZIEHEN: {t} liegt {pct:+.1f}% im Plus. Stop-Loss im Broker jetzt auf Kaufkurs ({i['entry']:.2f}) setzen!")
                i["be"] = True
        except Exception:
            pass

def run_scanner(state):
    if len(state["open_trades"]) >= MAX_TRADES:
        return
    today = datetime.now().strftime("%Y-%m-%d")
    for m_name, (idx_sym, tickers) in MARKETS.items():
        try:
            ih = yf.Ticker(idx_sym).history(period="6mo")["Close"]
            green = ih.iloc[-1] > ih.rolling(50).mean().iloc[-1]
        except Exception:
            green = True
        for t in tickers:
            if t in state["open_trades"] or state["sent_signals"].get(t) == today:
                continue
            try:
                tk = yf.Ticker(t)
                h = tk.history(period="1y")
                if len(h) < 210:
                    continue
                cl, hi, lo, vo = h["Close"], h["High"], h["Low"], h["Volume"]
                cur = cl.iloc[-1]
                s20 = cl.rolling(20).mean().iloc[-1]
                s50 = cl.rolling(50).mean().iloc[-1]
                s150 = cl.rolling(150).mean().iloc[-1]
                s200 = cl.rolling(200).mean().iloc[-1]
                s200_old = cl.rolling(200).mean().iloc[-21]
                tr = pd.concat([hi - lo, (hi - cl.shift()).abs(), (lo - cl.shift()).abs()], axis=1).max(axis=1)
                atr = tr.rolling(14).mean().iloc[-1]
                try:
                    cal = tk.calendar
                    if isinstance(cal, dict) and cal.get("Earnings Date"):
                        ed = pd.to_datetime(cal["Earnings Date"][0]).tz_localize(None)
                        if 0 <= (ed - datetime.now()).days <= 5:
                            continue
                except Exception:
                    pass
                sh = POSITION_SIZE_EUR / cur
                if green and cur > s50 > s150 > s200 and s200 > s200_old and cur >= hi.iloc[-51:-1].max() and vo.iloc[-1] >= 1.5 * vo.iloc[-21:-1].mean():
                    sl = cur - 2.0 * atr
                    tp = cur * 1.14
                    send_msg(f"KAUFSIGNAL STRAT B (Breakout)\nAktie: {t} ({m_name})\nKurs: {cur:.2f} | Betrag: {POSITION_SIZE_EUR:.0f} EUR (ca. {sh:.2f} Stk)\nStop-Loss: {sl:.2f} | Ziel (+14%): {tp:.2f}\nDepot: {len(state['open_trades'])}/{MAX_TRADES}\nAntwort bei Kauf: /kauf {t} {cur:.2f} B")
                    state["sent_signals"][t] = today
                    continue
                drop = ((cur - hi.max()) / hi.max()) * 100
                if drop <= -15.0 and cur > s20:
                    inf = tk.info
                    roe = inf.get("returnOnEquity", 0) or 0
                    rev = inf.get("revenueGrowth", 0) or 0
                    tpe = inf.get("trailingPE", 0) or 0
                    fpe = inf.get("forwardPE", 0) or 0
                    if roe >= 0.15 and rev > 0 and tpe > 0 and 0 < fpe <= tpe * 0.85:
                        sl = cur * 0.92
                        tp = cur * 1.22
                        send_msg(f"KAUFSIGNAL STRAT C (Qualitaet)\nAktie: {t} ({m_name})\nKurs: {cur:.2f} ({drop:.1f}% unter Hoch)\nBetrag: {POSITION_SIZE_EUR:.0f} EUR (ca. {sh:.2f} Stk)\nStop-Loss (-8%): {sl:.2f} | Ziel (+22%): {tp:.2f}\nROE: {roe*100:.1f}% | Depot: {len(state['open_trades'])}/{MAX_TRADES}\nAntwort bei Kauf: /kauf {t} {cur:.2f} C")
                        state["sent_signals"][t] = today
            except Exception:
                pass

if __name__ == "__main__":
    st = load_state()
    st = handle_commands(st)
    check_trades(st)
    run_scanner(st)
    save_state(st)
