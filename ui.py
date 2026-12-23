import requests

def send_btn(tg_url, chat_id, txt, buttons=None):
    if not chat_id or "None" in tg_url:
        return
    kb = {
        "keyboard": [[{"text": "📊 Depot-Status"}, {"text": "📈 Auswertung"}]],
        "resize_keyboard": True
    }
    payload = {"chat_id": chat_id, "text": txt, "parse_mode": "Markdown", "reply_markup": kb}
    requests.post(f"{tg_url}/sendMessage", json=payload)

def ack_callback(tg_url, cb_id, note=""):
    pass

def menu_buttons():
    return None

def buy_buttons(ticker, price, strat, sl):
    return None

def sell_buttons(ticker):
    return None
