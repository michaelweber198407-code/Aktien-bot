from datetime import datetime
from zoneinfo import ZoneInfo
import yfinance as yf
import pandas as pd

def is_us_open_de():
    now_de = datetime.now(ZoneInfo("Europe/Berlin"))
    return (now_de.hour > 15) or (now_de.hour == 15 and now_de.minute >= 30)

def get_today_de():
    return datetime.now(ZoneInfo("Europe/Berlin")).strftime("%Y-%m-%d")

def is_vix_calm():
    try:
        return float(yf.Ticker("^VIX").fast_info["last_price"]) < 25.0
    except Exception:
        return True

def calc_rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, 1e-9)
    return 100 - (100 / (1 + rs))

def check_strat_b(cur_r, cl, hi, vo, green, vix_ok, idx_perf60):
    s50 = cl.rolling(50).mean().iloc[-1]
    s150 = cl.rolling(150).mean().iloc[-1]
    s200 = cl.rolling(200).mean().iloc[-1]
    s200_old = cl.rolling(200).mean().iloc[-21]
    rsl = (cur_r / cl.iloc[-60]) / idx_perf60
    ok = (
        green and vix_ok and rsl > 1.05
        and cur_r > s50 > s150 > s200 and s200 > s200_old
        and cur_r >= hi.iloc[-51:-1].max()
        and vo.iloc[-1] >= 1.5 * vo.iloc[-21:-1].mean()
    )
    return ok, rsl

def check_strat_c(cur_r, cl, hi, inf):
    s20 = cl.rolling(20).mean().iloc[-1]
    drop = ((cur_r - hi.max()) / hi.max()) * 100
    rsi_s = calc_rsi(cl, 14)
    rsi_now = float(rsi_s.iloc[-1])
    if not (-35.0 <= drop <= -15.0 and cur_r > s20 and rsi_s.iloc[-10:].min() < 35 and rsi_now > 40):
        return False, drop, rsi_now, 0.0
    roe = inf.get("returnOnEquity", 0) or 0
    rev = inf.get("revenueGrowth", 0) or 0
    tpe = inf.get("trailingPE", 0) or 0
    fpe = inf.get("forwardPE", 0) or 0
    ok = roe >= 0.15 and rev > 0 and tpe > 0 and 0 < fpe <= tpe * 0.85
    return ok, drop, rsi_now, roe
