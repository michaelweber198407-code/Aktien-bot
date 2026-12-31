from datetime import datetime
from zoneinfo import ZoneInfo
import yfinance as yf
import pandas as pd

ZINS_TAGE_2027 = {
    "2027-01-27", "2027-02-04", "2027-03-17", "2027-03-18",
    "2027-04-28", "2027-04-29", "2027-06-09", "2027-06-10",
    "2027-07-22", "2027-07-28", "2027-09-09", "2027-09-22",
    "2027-10-28", "2027-11-03", "2027-12-15", "2027-12-16"
}

def can_trade_market(market):
    now_de = datetime.now(ZoneInfo("Europe/Berlin"))
    if now_de.weekday() >= 5: return False
    if now_de.weekday() == 4 and (now_de.hour > 16 or (now_de.hour == 16 and now_de.minute >= 30)): return False
    if market in ["DAX", "EU"]:
        t = now_de.hour * 60 + now_de.minute
        return 9 * 60 + 15 <= t <= 17 * 60 + 25
    if market == "UK":
        now_uk = datetime.now(ZoneInfo("Europe/London"))
        t = now_uk.hour * 60 + now_uk.minute
        return 8 * 60 + 15 <= t <= 16 * 60 + 25
    if market == "US":
        now_us = datetime.now(ZoneInfo("America/New_York"))
        t = now_us.hour * 60 + now_us.minute
        return 9 * 60 + 45 <= t <= 15 * 60 + 45
    return True

def is_macro_safe():
    if datetime.now(ZoneInfo("Europe/Berlin")).strftime("%Y-%m-%d") in ZINS_TAGE_2027: return False
    try: return float(yf.Ticker("^VIX").fast_info["last_price"]) < 25.0
    except Exception: return True

def ex_div_days(inf):
    ts = inf.get("exDividendDate")
    if not ts: return None
    try:
        ex_dt = datetime.fromtimestamp(ts, ZoneInfo("Europe/Berlin")).date()
        return (ex_dt - datetime.now(ZoneInfo("Europe/Berlin")).date()).days
    except Exception: return None

def calc_rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    return 100 - (100 / (1 + gain / loss.replace(0, 1e-9)))

def check_strat_b(cur_r, cl, hi, vo, atr_r, green, macro_ok, idx_p60):
    s50, s150, s200 = cl.rolling(50).mean().iloc[-1], cl.rolling(150).mean().iloc[-1], cl.rolling(200).mean().iloc[-1]
    rsl = (cur_r / cl.iloc[-60]) / idx_p60
    sl_pct = (2.0 * atr_r) / cur_r
    ok = (green and macro_ok and rsl > 1.05 and sl_pct <= 0.075 and cur_r > s50 > s150 > s200 and s200 > cl.rolling(200).mean().iloc[-21] and cur_r >= hi.iloc[-51:-1].max() and vo.iloc[-1] >= 1.5 * vo.iloc[-21:-1].mean())
    return ok, rsl, sl_pct

def check_strat_c(cur_r, cl, hi, lo, inf):
    s20 = cl.rolling(20).mean().iloc[-1]
    hi52, lo52 = float(hi.max()), float(lo.min())
    drop = ((cur_r - hi52) / hi52) * 100
    fibo = ((hi52 - cur_r) / max(hi52 - lo52, 0.01)) * 100
    fibo_lbl = f"⭐ TOP-Fibo ({fibo:.0f}%)" if 58 <= fibo <= 65 else f"Fibo-Zone: {fibo:.0f}%"
    rsi_s = calc_rsi(cl, 14)
    rsi_now = float(rsi_s.iloc[-1])
    if not (-35.0 <= drop <= -15.0 and cur_r > s20 and rsi_s.iloc[-10:].min() < 35 and rsi_now > 40):
        return False, drop, rsi_now, 0.0, fibo_lbl
    roe, rev, tpe, fpe = inf.get("returnOnEquity", 0) or 0, inf.get("revenueGrowth", 0) or 0, inf.get("trailingPE", 0) or 0, inf.get("forwardPE", 0) or 0
    return (roe >= 0.15 and rev > 0 and tpe > 0 and 0 < fpe <= tpe * 0.85), drop, rsi_now, roe, fibo_lbl

def check_strat_d(cur_r, cl, hi, inf):
    dy = inf.get("dividendYield") or 0
    dy_pct = dy * 100 if dy < 1 else dy
    pr = (inf.get("payoutRatio") or 1) * 100
    roe = (inf.get("returnOnEquity") or 0) * 100
    pe = inf.get("trailingPE") or 999
    sec = inf.get("sector", "Other")
    fcf = inf.get("freeCashflow")
    fcf_ok = True if sec == "Financial Services" else (fcf is not None and fcf > 0)
    drop = ((cur_r - float(hi.max())) / float(hi.max())) * 100
    rsi_now = float(calc_rsi(cl, 14).iloc[-1])
    ok = (3.0 <= dy_pct <= 7.5 and 0 < pr < 75.0 and fcf_ok and roe >= 12.0 and 0 < pe < 20.0 and drop <= -15.0 and rsi_now < 35.0)
    return ok, dy_pct, pr, roe, pe, drop, rsi_now
