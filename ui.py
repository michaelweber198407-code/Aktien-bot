import requests

def send_btn(tg_url, chat_id, txt, buttons=None):
    if not chat_id or "None" in tg_url:
        return
    payload = {"chat_id": chat_id, "text": txt, "parse_mode": "Markdown"}
    if buttons:
        payload["reply_markup"] = {"inline_keyboard": buttons}
    requests.post(f"{tg_url}/sendMessage", json=payload)

def ack_callback(tg_url, cb_id, note="Gespeichert!"):
    try:
        requests.post(f"{tg_url}/answerCallbackQuery", json={"callback_query_id": cb_id, "text": note}, timeout=5)
    except Exception:
        pass

def menu_buttons():
    return [[{"text": "📊 Depot-Status", "callback_data": "CMD|STATUS"}, {"text": "📈 Auswertung", "callback_data": "CMD|REPORT"}]]

def buy_buttons(ticker, price, strat, sl):
    return [
        [{"text": f"✅ {ticker} als Gekauft speichern", "callback_data": f"BUY|{ticker}|{price:.2f}|{strat}|{sl:.2f}"}],
        [{"text": "📊 Status", "callback_data": "CMD|STATUS"}, {"text": "📈 Auswertung", "callback_data": "CMD|REPORT"}]
    ]

def sell_buttons(ticker):
    return [
        [{"text": f"🚪 {ticker} jetzt schließen", "callback_data": f"SELL|{ticker}"}],
        [{"text": "📊 Status", "callback_data": "CMD|STATUS"}, {"text": "📈 Auswertung", "callback_data": "CMD|REPORT"}]
    ]
