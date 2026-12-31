import requests, yfinance as yf
from datetime import datetime
from auswertung import build_report
from ui import send_btn
from filter import ex_div_days
from texte import msg_buy_ok
from dividenden import eval_div_stock, build_div_report

def do_buy(st, t, p, s, today, tg, chat_id, max_t, pos_eur, fee):
    if len(st["open"]) >= max_t:
        send_btn(tg, chat_id, f"⚠️ *Depot voll ({max_t}/{max_t})!* Erst `/verkauf TICKER` senden.")
        return
    meta = st.get("sig_meta", {}).get(t, {})
    sl = p * (1.0 - meta.get("sl_pct", 0.06 if s == "B" else 0.08))
    be_net, tp = p * (1.0 + (2 * fee) / pos_eur), p * (1.14 if s == "B" else 1.22)
    st["open"][t] = {"entry": p, "strat": s, "sl": sl, "be_net": be_net, "tp_p": tp, "sector": meta.get("sector", "Other"), "date": today, "be": False, "tp": False, "sl_hit": False, "t_warn": False}
    send_btn(tg, chat_id, msg_buy_ok(t, p, s, sl, be_net, tp, len(st["open"]), max_t))

def handle_telegram(st, tg, chat_id, today, eur_fn, max_t, pos_eur, fee):
    try: res = requests.get(f"{tg}/getUpdates", params={"offset": st.get("upd", 0) + 1}, timeout=10).json().get("result", [])
    except Exception: res = []
    for item in res:
        st["upd"] = item["update_id"]
        msg = item.get("message", {})
        if str(msg.get("chat", {}).get("id")) != chat_id: continue
        pts = msg.get("text", "").strip().split()
        if not pts: continue
        cmd = pts[0].lower()
        if cmd == "/kauf" and len(pts) >= 3:
            try: do_buy(st, pts[1].upper(), float(pts[2].replace(",", ".")), pts[3].upper() if len(pts) >= 4 else "B", today, tg, chat_id, max_t, pos_eur, fee)
            except ValueError: send_btn(tg, chat_id, "❌ Beispiel: `/kauf INGA.AS 27.45 C`")
        elif cmd == "/verkauf" and len(pts) >= 2 and pts[1].upper() in st["open"]:
            t = pts[1].upper(); del st["open"][t]; send_btn(tg, chat_id, f"🚪 *Geschlossen:* `{t}` | Frei: *{max_t - len(st['open'])}/{max_t}*")
        elif cmd == "/kauf_div" and len(pts) >= 3:
            try:
                t, p = pts[1].upper(), float(pts[2].replace(",", "."))
                st["div_open"][t] = {"entry": p, "date": today, "alert": ""}
                send_btn(tg, chat_id, f"💰 *Langfrist-Dividende gespeichert:* `{t}` zu *{p:.2f} €*\n*(3-Zonen-Ampel aktiv | Abruf mit /dividenden)*")
            except ValueError: send_btn(tg, chat_id, "❌ Beispiel: `/kauf_div ALV.DE 285.50`")
        elif cmd == "/verkauf_div" and len(pts) >= 2 and pts[1].upper() in st["div_open"]:
            t = pts[1].upper(); del st["div_open"][t]; send_btn(tg, chat_id, f"🚪 *Aus Dividenden-Depot entfernt:* `{t}`")
        elif cmd in ["/status", "📊"]:
            if not st["open"]: send_btn(tg, chat_id, f"📊 *Depot-Status:* 0/{max_t} Plätzen belegt.")
            else:
                lines = [f"📊 *Aktive Swing-Trades ({len(st['open'])}/{max_t}):*"]
                for t, i in st["open"].items():
                    try: c = eur_fn(t); lines.append(f"• *{t}* [{i['strat']}]: {i['entry']:.2f} € → *{c:.2f} €* (*{((c-i['entry'])/i['entry'])*100:+.1f}%*) | `/verkauf {t}`")
                    except Exception: lines.append(f"• *{t}*: Kauf {i['entry']:.2f} € (`/verkauf {t}`)")
                send_btn(tg, chat_id, "\n".join(lines))
        elif cmd in ["/auswertung", "📈"]: send_btn(tg, chat_id, build_report(st, pos_eur))
        elif cmd in ["/dividenden", "💰"]: send_btn(tg, chat_id, build_div_report(st, eur_fn))

def check_all_positions(st, tg, chat_id, now_de, today, eur_fn, pos_eur):
    for t, i in list(st["open"].items()):
        try:
            c, entry, sl, be_net = eur_fn(t), i["entry"], i.get("sl", i["entry"]*0.92), i.get("be_net", i["entry"]*1.0133)
            pct, days = ((c - entry) / entry) * 100, (now_de.date() - datetime.strptime(i.get("date", today), "%Y-%m-%d").date()).days
            if c <= sl and not i.get("sl_hit"):
                ex_note = "\n⚠️ *Achtung: Heute Ex-Dividenden-Tag – Kursabschlag prüfen!*" if ex_div_days(yf.Ticker(t).info) == 0 else ""
                send_btn(tg, chat_id, f"🛑 *STOP-LOSS ERREICHT!*\n*{t}*: *{c:.2f} €* (Stop: {sl:.2f} € | *{pct:+.1f}%*){ex_note}\n👉 `/verkauf {t}`"); i["sl_hit"] = True
            elif pct >= (14.0 if i["strat"] == "B" else 22.0) and not i.get("tp"):
                send_btn(tg, chat_id, f"💰 *GEWINNMITNAHME!*\n*{t}*: *{c:.2f} €* (*{pct:+.1f}%*)\n👉 `/verkauf {t}`"); i["tp"] = True
            elif pct >= (7.0 if i["strat"] == "B" else 10.0) and not i.get("be"):
                send_btn(tg, chat_id, f"🛡️ *STOP NACHZIEHEN (Netto-BE)*\n*{t}*: *{c:.2f} €* (*{pct:+.1f}%*)\n👉 Stop im Broker auf *{be_net:.2f} €* setzen!"); i["be"], i["sl"] = True, be_net
            elif days >= 42 and not i.get("t_warn"):
                send_btn(tg, chat_id, f"⏳ *ZEIT-STOPP (30 Handelstage)*\n*{t}* seit 6 Wochen offen (*{pct:+.1f}%*).\n👉 `/verkauf {t}`"); i["t_warn"] = True
        except Exception: pass

    for t, info in list(st["div_open"].items()):
        try:
            zone, msg_txt, _, _ = eval_div_stock(t, info["entry"], eur_fn)
            if zone in ["GREEN", "RED"] and info.get("alert") != f"{zone}_{today[:7]}": send_btn(tg, chat_id, msg_txt); info["alert"] = f"{zone}_{today[:7]}"
        except Exception: pass

    if now_de.weekday() == 6 and now_de.hour >= 18 and st.get("sun_rep") != today:
        send_btn(tg, chat_id, f"🗓️ *SONNTAGS-REPORT*\n\n{build_report(st, pos_eur)}"); st["sun_rep"] = today
