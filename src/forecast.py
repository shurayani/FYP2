"""Spending forecast (Module 8, FR11, Section 5.6.8).

Primary layer : Prophet, fully offline - next-month forecast per category with confidence interval.
    A category needs at least MIN_MONTHS_FOR_FORECAST COMPLETE months of history (the current month is not
    complete, so it is not used). Only the last MAX_HISTORY_MONTHS months are used.
Secondary layer: optional Gemini insights (utils/gemini_helper) when online; skipped silently otherwise."""
import logging
from datetime import date

import pandas as pd

from src import analytics, db_manager as db
from utils import gemini_helper
from utils.config import MIN_MONTHS_FOR_FORECAST

MAX_HISTORY_MONTHS = 12

logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
logging.getLogger("prophet").setLevel(logging.WARNING)


def target_month() -> str:
    """The forecast target is the calendar month after the current one."""
    return analytics.add_months(analytics.month_str(date.today()), 1)


def _category_monthly(df: pd.DataFrame, category_id: str, last_complete: str) -> pd.DataFrame:
    first_allowed = analytics.add_months(last_complete, -(MAX_HISTORY_MONTHS - 1))
    month = df["date"].dt.strftime("%Y-%m")
    d = df[(df["category_id"] == category_id) & (month <= last_complete) & (month >= first_allowed)].copy()
    if d.empty:
        return pd.DataFrame(columns=["ds", "y"])
    d["m"] = d["date"].dt.to_period("M")
    g = d.groupby("m")["amount"].sum()
    # months with no spending must appear as 0, otherwise Prophet would think they never existed
    full = pd.period_range(g.index.min(), pd.Period(last_complete), freq="M")
    g = g.reindex(full, fill_value=0.0)
    return pd.DataFrame({"ds": g.index.to_timestamp(), "y": g.values})


def prophet_forecast(series: pd.DataFrame, periods: int):
    """Fit Prophet on monthly totals and return (yhat, lower, upper) for the last future month."""
    from prophet import Prophet
    logging.getLogger("cmdstanpy").setLevel(logging.WARNING)     # silence per-fit INFO chatter
    # Seasonality is off: with at most 12 monthly points Prophet cannot learn a yearly pattern, and weekly/daily
    # patterns do not exist in monthly totals. What is left = trend (+ uncertainty).
    # interval_width=0.8 -> 80 % interval: the real amount should fall between lower and upper 8 times out of 10.
    m = Prophet(yearly_seasonality=False, weekly_seasonality=False, daily_seasonality=False,
                interval_width=0.8)
    m.fit(series)
    future = m.make_future_dataframe(periods=periods, freq="MS")
    fc = m.predict(future).iloc[-1]
    return max(0.0, float(fc["yhat"])), max(0.0, float(fc["yhat_lower"])), max(0.0, float(fc["yhat_upper"]))


def generate_forecasts(user_id) -> dict:
    """(Re)calculate next-month forecasts for every category with enough history and save them.
    Returns {"saved": n, "skipped": [category names], "target": month}."""
    df = analytics.transactions_df(user_id)
    target = target_month()
    saved, skipped = 0, []
    if df.empty:
        return {"saved": 0, "skipped": [], "target": target}
    last_complete = analytics.add_months(analytics.month_str(date.today()), -1)
    for _, cat in df[["category_id", "category_name"]].drop_duplicates().iterrows():
        series = _category_monthly(df, cat["category_id"], last_complete)
        if len(series) < MIN_MONTHS_FOR_FORECAST or series["y"].sum() <= 0:   # too little history -> skipped
            skipped.append(cat["category_name"])
            continue
        yhat, lo, hi = prophet_forecast(series, 2)       # last complete month -> this month -> target month   # periods=2: last complete month -> this month -> NEXT month
        db.save_forecast(user_id, cat["category_id"], target, yhat, lo, hi)
        saved += 1
    # Recurring bills are known costs: next month cannot be lower than the active bills of a category.
    # Example: rent RM 230 every month, but Prophet has too little Rent history -> the forecast for Rent is RM 230.
    bills = [b for b in db.get_bills(user_id) if b["status"] == "active"]
    by_cat = {}
    for b in bills:
        by_cat.setdefault(b["category_id"], [b["category_name"], 0.0])[1] += float(b["amount"])
    current = {f["category_id"]: f for f in db.get_forecasts(user_id, target)}
    from_bills = []
    for cid, (name, amt) in by_cat.items():
        f = current.get(cid)
        if f is None:
            db.save_forecast(user_id, cid, target, amt, amt, amt)
            saved += 1
            skipped = [x for x in skipped if x != name]
        elif f["forecast_amount"] < amt or (f["confidence_lower"] or 0) < amt:
            db.save_forecast(user_id, cid, target, max(f["forecast_amount"], amt), max(f["confidence_lower"] or 0, amt),
                             max(f["confidence_upper"] or 0, amt))
        from_bills.append((name, amt))
    return {"saved": saved, "skipped": skipped, "target": target, "from_bills": from_bills}


def forecast_summary(user_id, month: str) -> dict:
    """Structured summary sent to Gemini for insights."""
    f = db.get_forecasts(user_id, month)
    cur = analytics.monthly_summary(user_id, analytics.month_str(date.today()))
    budgets = db.get_budgets(user_id, month)
    return {
        "forecast_month": month,
        "forecasts": [{"category": x["category_name"], "forecast": round(x["forecast_amount"], 2),
                       "low": round(x["confidence_lower"] or 0, 2), "high": round(x["confidence_upper"] or 0, 2)}
                      for x in f],
        "current_month_actual": [{"category": r["category_name"], "total": round(float(r["total"]), 2)}
                                 for _, r in cur.iterrows()],
        "budgets": [{"category": b["category_name"], "amount": b["budget_amount"]} for b in budgets],
    }


def get_ai_insights(user_id, month: str, language: str = "English"):
    """Optional layer. Returns text, or None if offline / no key / request fails (silent skip)."""
    from src.ocr_module import is_online
    if not gemini_helper.is_configured() or not is_online():
        return None
    try:
        return gemini_helper.generate_insights(forecast_summary(user_id, month), language)
    except Exception:
        return None
