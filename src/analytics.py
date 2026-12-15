"""Spending aggregation and per-category Z-score anomaly detection (Module 7, FR10, Section 5.6.7)."""
from datetime import date

import numpy as np
import pandas as pd

from src import db_manager as db
from utils import settings
from utils.config import ANOMALY_Z_THRESHOLD, MIN_SAMPLES_FOR_ZSCORE


# ----------------------------------------------------------------- helpers
def month_str(d: date) -> str:
    return d.strftime("%Y-%m")


def month_bounds(month: str):
    """'2026-02' -> ('2026-02-01', '2026-02-28'): first and last day of the month."""
    y, m = map(int, month.split("-"))
    start = date(y, m, 1)
    end = date(y + (m == 12), (m % 12) + 1, 1)
    return start.isoformat(), (pd.Timestamp(end) - pd.Timedelta(days=1)).date().isoformat()


def add_months(month: str, n: int) -> str:
    """add_months('2026-11', 2) -> '2027-01'. Months are counted as year*12 + month so December wraps correctly."""
    y, m = map(int, month.split("-"))
    idx = y * 12 + (m - 1) + n
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def transactions_df(user_id, start=None, end=None) -> pd.DataFrame:
    """The user's transactions as a pandas DataFrame (one row per transaction), dates converted to real dates."""
    rows = db.get_transactions(user_id, start=start, end=end)
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["id", "merchant", "date", "amount", "category_id", "category_name",
                                     "is_manual", "z_score", "is_anomaly"])
    df["date"] = pd.to_datetime(df["date"])
    # split bills: 'paid' = what left the wallet; 'amount' = the user's own share, used by every analysis
    # (budgets, reports, Z-scores, forecasts). RM 60 dinner, RM 40 owed by friends -> amount 20.
    df["paid"] = df["amount"].astype(float)
    if "others_share" in df:
        df["amount"] = (df["paid"] - df["others_share"].fillna(0).astype(float)).clip(lower=0).round(2)
    return df


# ----------------------------------------------------------------- aggregation
def monthly_summary(user_id, month: str) -> pd.DataFrame:
    """Total expenditure by category for a month (grouped)."""
    s, e = month_bounds(month)
    df = transactions_df(user_id, s, e)
    if df.empty:
        return pd.DataFrame(columns=["category_id", "category_name", "total", "count"])
    # one row per category: total = sum of amounts, count = number of transactions
    g = df.groupby(["category_id", "category_name"]).agg(total=("amount", "sum"), count=("amount", "size"))
    return g.reset_index().sort_values("total", ascending=False)


def monthly_totals(user_id, months: int = 6, end_month: str = None) -> pd.DataFrame:
    end_month = end_month or month_str(date.today())
    start_month = add_months(end_month, -(months - 1))
    df = transactions_df(user_id, month_bounds(start_month)[0], month_bounds(end_month)[1])
    idx = [add_months(start_month, i) for i in range(months)]
    if df.empty:
        return pd.DataFrame({"month": idx, "total": 0.0})
    df["month"] = df["date"].dt.strftime("%Y-%m")
    t = df.groupby("month")["amount"].sum().reindex(idx, fill_value=0.0)
    return pd.DataFrame({"month": idx, "total": t.values})


def budget_vs_actual(user_id, month: str) -> pd.DataFrame:
    """One row per budgeted category: budget, actual, remaining, percent used."""
    budgets = pd.DataFrame(db.get_budgets(user_id, month))
    if budgets.empty:
        return pd.DataFrame(columns=["budget_id", "category_id", "category_name", "budget", "actual",
                                     "remaining", "pct"])
    actual = monthly_summary(user_id, month).set_index("category_id")["total"]
    out = []
    for _, b in budgets.iterrows():
        a = float(actual.get(b["category_id"], 0.0))
        bud = float(b["budget_amount"])
        out.append(dict(budget_id=b["id"], category_id=b["category_id"], category_name=b["category_name"],
                        budget=bud, actual=a, remaining=bud - a, pct=(a / bud * 100 if bud > 0 else 0.0)))
    return pd.DataFrame(out)


def budget_pace(user_id, month: str = None, today: date = None) -> pd.DataFrame:
    """budget_vs_actual + how fast the money is going (current month only).
    safe_per_day = what is left / days left (today included): spend at most this much per day to stay in budget.
    projected    = spent so far / days passed x days in the month (if the current pace continues).
    over_on      = the date the budget will be passed at this pace (None = it will not, 'now' = already passed).
    Example: budget RM 300, spent RM 200 by 10 Nov (30-day month) -> pace RM 20/day -> projected RM 600 ->
    passes RM 300 on day 15 (300 / 20) -> over_on = 15 Nov; safe_per_day = RM 100 / 21 days = RM 4.76."""
    today = today or date.today()
    month = month or month_str(today)
    bva = budget_vs_actual(user_id, month)
    if bva.empty or month != month_str(today):
        for col in ("safe_per_day", "projected", "over_on", "days_left"):
            bva[col] = None
        return bva
    first, last = (date.fromisoformat(d) for d in month_bounds(month))
    days_in_month = (last - first).days + 1
    days_left = days_in_month - today.day + 1
    rows = []
    for _, b in bva.iterrows():
        rate = b["actual"] / today.day
        projected = rate * days_in_month
        if b["actual"] > b["budget"]:
            over_on = "now"
        elif rate > 0 and projected > b["budget"]:
            over_on = date(first.year, first.month, min(days_in_month, int(np.ceil(b["budget"] / rate))))
        else:
            over_on = None
        rows.append(dict(safe_per_day=max(0.0, b["remaining"]) / days_left, projected=projected,
                         over_on=over_on, days_left=days_left))
    extra = pd.DataFrame(rows)
    extra["over_on"] = pd.Series([r["over_on"] for r in rows], dtype=object)   # keep None as None (not NaN)
    return pd.concat([bva.reset_index(drop=True), extra], axis=1)


def overspend_check(user_id, parts, txn_date) -> list:
    """parts = [(category_id, amount), ...] about to be saved. Returns the budgets this would push over:
    [{category_name, budget, before, after}] (empty list = within budget or no budget set)."""
    bva = budget_vs_actual(user_id, month_str(txn_date))
    if bva.empty:
        return []
    totals = {}
    for cid, amt in parts:
        totals[cid] = totals.get(cid, 0.0) + float(amt)
    out = []
    for _, b in bva.iterrows():
        add = totals.get(b["category_id"], 0.0)
        if add > 0 and b["actual"] + add > b["budget"] + 1e-9:
            out.append(dict(category_name=b["category_name"], budget=float(b["budget"]),
                            before=float(b["actual"]), after=float(b["actual"] + add)))
    return out


def progress_colour(pct: float) -> str:   # used by the Budget page
    """green < 75 %, amber 75-99 %, red >= 100 % (Section 5.4.6)."""
    return "#0B6B4F" if pct < 75 else ("#D08A00" if pct < 100 else "#C2410C")


# ----------------------------------------------------------------- anomaly detection
def compute_zscores(df: pd.DataFrame) -> pd.DataFrame:
    """Z = (amount - mean_category) / std_category, computed independently per category."""
    # Example (Food, 6 transactions): 10, 12, 11, 9, 13, 60 -> mean 19.17, SD 18.31 (ddof=0, population SD)
    # Z of RM 60 = (60 - 19.17) / 18.31 = 2.23 > 2.0 -> anomaly.
    # Categories with fewer than MIN_SAMPLES_FOR_ZSCORE transactions, or where every amount is the same (SD = 0),
    # keep Z = 0: there is no reliable 'normal' to compare with.
    df = df.copy()
    df["z"] = 0.0
    for _, idx in df.groupby("category_id").groups.items():
        amounts = df.loc[idx, "amount"].astype(float)
        if len(amounts) < MIN_SAMPLES_FOR_ZSCORE:
            continue
        std = amounts.std(ddof=0)   # ddof=0: divide by n (population SD); with ddof=1 it would divide by n-1
        if std == 0 or np.isnan(std):
            continue
        df.loc[idx, "z"] = (amounts - amounts.mean()) / std
    return df


def detect_anomalies(user_id) -> dict:
    """Recompute Z-scores for all of the user's transactions, write z_score / is_anomaly back to
    TRANSACTIONS and create ANOMALY_ALERTS rows for new anomalies. Returns counts."""
    df = transactions_df(user_id)
    if df.empty:
        return {"flagged": 0, "new_alerts": 0}
    # recomputed for ALL transactions, because one new amount changes the mean and SD of its category
    df = compute_zscores(df)
    threshold = settings.z_threshold()            # 2.0 by default; the admin can raise it (Admin Panel)
    new_alerts = flagged = 0
    for _, r in df.iterrows():
        z = round(float(r["z"]), 4)
        is_anom = int(abs(z) > threshold)
        old_z = r["z_score"] if pd.notna(r["z_score"]) else None
        if old_z is None or abs(old_z - z) > 1e-6 or int(r["is_anomaly"]) != is_anom:
            db.update_transaction(r["id"], user_id, z_score=z, is_anomaly=is_anom)
        alert = db.get_alert_for_transaction(r["id"])
        if is_anom:
            flagged += 1
            if alert is None:
                db.add_alert(user_id, r["id"], z)
                new_alerts += 1
            elif alert["status"] == "active" and abs(alert["z_score"] - z) > 1e-6:
                db.update_alert(alert["id"], user_id, z_score=z)
        # no longer unusual (more similar amounts were added, or the admin raised the threshold) -> remove the
        # automatic alert; alerts the admin flagged by hand (|Z| <= 2) and alerts the user already answered stay
        elif alert is not None and alert["status"] == "active" and abs(alert["z_score"]) > ANOMALY_Z_THRESHOLD:
            db.update_alert(alert["id"], user_id, is_deleted=1)     # no longer anomalous (auto alerts only)
    return {"flagged": flagged, "new_alerts": new_alerts}


def severity(z: float) -> str:
    """|Z| >= 3 -> High (very rare: about 0.3 % of normal data), otherwise Medium."""
    z = abs(z)
    return "High" if z >= 3 else "Medium"


# ----------------------------------------------------------------- report content (Module 6)
def build_report(user_id, month: str) -> dict:
    s, e = month_bounds(month)
    df = transactions_df(user_id, s, e)
    summary = monthly_summary(user_id, month)
    bva = budget_vs_actual(user_id, month)
    budget_map = {r["category_id"]: r for _, r in bva.iterrows()} if not bva.empty else {}
    total = float(df["amount"].sum()) if not df.empty else 0.0
    cats = []
    for _, r in summary.iterrows():
        b = budget_map.get(r["category_id"])
        cats.append(dict(category=r["category_name"], total=round(float(r["total"]), 2), count=int(r["count"]),
                         share=round(float(r["total"]) / total * 100, 1) if total else 0.0,
                         budget=round(float(b["budget"]), 2) if b is not None else None,
                         variance=round(float(b["budget"] - r["total"]), 2) if b is not None else None))
    # budgeted categories with no spending
    spent_ids = set(summary["category_id"]) if not summary.empty else set()
    for cid, b in budget_map.items():
        if cid not in spent_ids:
            cats.append(dict(category=b["category_name"], total=0.0, count=0, share=0.0,
                             budget=round(float(b["budget"]), 2), variance=round(float(b["budget"]), 2)))
    prev_total = float(analytics_total(user_id, add_months(month, -1)))
    change = round((total - prev_total) / prev_total * 100, 1) if prev_total else None
    days = pd.Period(month).days_in_month
    top_merchants = []
    daily = []
    if not df.empty:
        tm = df.groupby("merchant").agg(total=("amount", "sum"), visits=("amount", "size")) \
               .sort_values("total", ascending=False).head(5).reset_index()
        top_merchants = [dict(merchant=r["merchant"], total=round(float(r["total"]), 2), visits=int(r["visits"]))
                         for _, r in tm.iterrows()]
        d = df.groupby(df["date"].dt.strftime("%Y-%m-%d"))["amount"].sum()
        daily = [dict(date=k, total=round(float(v), 2)) for k, v in d.items()]
    trends = []
    if change is not None:
        trends.append(f"Spending {'rose' if change > 0 else 'fell'} {abs(change)}% compared with the previous month.")
    over = [c["category"] for c in cats if c["variance"] is not None and c["variance"] < 0]
    if over:
        trends.append("Over budget in: " + ", ".join(over) + ".")
    return dict(month=month, total=round(total, 2), transaction_count=int(len(df)),
                avg_daily=round(total / days, 2), categories=cats,
                top_category=cats[0]["category"] if cats else None, top_merchants=top_merchants,
                daily=daily, prev_total=round(prev_total, 2), change_pct=change,
                trends=trends, trend_months=monthly_totals(user_id, 6, month).to_dict("records"))


def analytics_total(user_id, month):
    s, e = month_bounds(month)
    df = transactions_df(user_id, s, e)
    return float(df["amount"].sum()) if not df.empty else 0.0


def insight_tips(user_id) -> list:
    """Simple rule-based expenditure recommendations for the dashboard insight panel."""
    month = month_str(date.today())
    tips = []
    bva = budget_vs_actual(user_id, month)
    if not bva.empty:
        for _, r in bva.iterrows():
            if r["pct"] >= 100:
                tips.append(f"You have exceeded your {r['category_name']} budget (RM {r['actual']:.2f} of RM {r['budget']:.2f}).")
            elif r["pct"] >= 75:
                tips.append(f"{r['category_name']} is at {r['pct']:.0f}% of its budget - slow down for the rest of the month.")
    s = monthly_summary(user_id, month)
    if not s.empty:
        top = s.iloc[0]
        tips.append(f"Your biggest spending category this month is {top['category_name']} (RM {top['total']:.2f}).")
    if not tips:
        tips.append("Record a few transactions and set budgets to get personalised tips.")
    return tips[:4]
