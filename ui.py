import requests

def send_btn(tg_url, chat_id, txt, buttons=None):
    if not chat_id or "None" in tg_url:
        return
    kb = {
        "keyboard": [
            [{"text": "📊 Depot-Status"}, {"text": "📈 Auswertung"}],
            [{"text": "💰 Dividenden-Depot"}]
        ],
        "resize_keyboard": True
    }
    payload = {"chat_id": chat_id, "text": txt, "parse_mode": "Markdown", "reply_markup": kb}
    requests.post(f"{tg_url}/sendMessage", json=payload)
