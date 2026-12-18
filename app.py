"""IPECS - Streamlit entry point: navigation, sidebar (dark mode + language toggles) and Dashboard.
Run with:  streamlit run app.py"""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from pathlib import Path

_ICON = Path(__file__).resolve().parent / "pwa" / "icon-192.png"
st.set_page_config(page_title="IPECS", page_icon=str(_ICON) if _ICON.exists() else None, layout="wide")

from src import analytics, auth, cloud_mode, db_manager as db, forecast as fc
from utils import ui
from utils.i18n import t
from utils.config import IS_MOBILE

auth.init()                                    # create DB, seed 7 categories + admin on first launch


@st.cache_resource(show_spinner="Preparing the demo account (first start only, about a minute)...")
def _seed_demo_once():
    """Optional (IPECS_DEMO = "1"): create demo / demo123 with sample data once per server start."""
    if db.get_user_by_username("demo"):
        return True
    import subprocess
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parent
    done = subprocess.run([sys.executable, str(root / "scripts" / "seed_demo_data.py")], cwd=str(root),
                          capture_output=True, text=True)
    return done.returncode == 0


import os                                      # noqa: E402
if cloud_mode.ready() and cloud_mode.local_user_count() == 0:       # cloud database empty -> pull it back
    with st.spinner("Loading saved accounts and transactions..."):
        _restored = cloud_mode.restore_if_empty()
    if _restored and _restored.get("error"):
        st.warning("Saved data could not be loaded from Supabase yet: " + _restored["error"])
if cloud_mode.ready():                         # hosted: use the model the admin retrained (checked every 10 min)
    from src import model_store
    model_store.refresh_if_newer()
if os.getenv("IPECS_DEMO") == "1":
    _seed_demo_once()

# language comes from the EN / BM switch at the top right
st.session_state.setdefault("lang_choice", "EN")
st.session_state["lang"] = "ms" if st.session_state.get("lang_choice") == "BM" else "en"

# ----------------------------------------------------------------------------- styling
# all styling lives in assets/ipecs.css; components/theme_sync tells it whether the light or dark theme is showing
BASE_CSS = "<style>" + (Path(__file__).resolve().parent / "assets" / "ipecs.css").read_text(encoding="utf-8") + "</style>"

# Dark mode is Streamlit's own dark theme ([theme.dark] in .streamlit/config.toml): the user picks Light, Dark or
# "use system setting" in the app menu (top right, Settings). No CSS filter, so text stays sharp.
st.markdown(BASE_CSS, unsafe_allow_html=True)
with st.container(key="themesync"):                 # tells the CSS which theme (light / dark) is showing
    ui.theme_sync()

# ----------------------------------------------------------------------------- dashboard page
# pages that only exist in the laptop (full) version. The phone version is the light companion for daily
# capture and checks (scan, add, transactions, split bills, bills, budgets, alerts); analysis and setup
# (reports, forecasts, categories, sync status, admin) are done on the laptop.
_LAPTOP_ONLY = {"views/4_Categories.py", "views/6_Reports.py", "views/8_Forecast.py"}


def page_link(path, **kw):
    """st.page_link that skips links to laptop-only pages when this is the mobile version."""
    if IS_MOBILE and path in _LAPTOP_ONLY:
        return
    st.page_link(path, **kw)


@st.fragment(run_every=20)
def admin_watch():
    """Admin sidebar: reactivation requests, checked in Supabase every 20 seconds while the app is open.
    A new request pops up as a notification without the admin pressing anything."""
    from src import admin_accounts
    reqs = admin_accounts.list_requests("pending")
    seen = st.session_state.setdefault("_req_seen", {r["id"] for r in reqs})
    new = [r for r in reqs if r["id"] not in seen]
    for r in new:
        st.toast(t("{u} asks to be reactivated", u=r["username"]), icon=":material/person_alert:")
    st.session_state["_req_seen"] = seen | {r["id"] for r in reqs}
    if reqs:
        st.markdown(f"<div class='side-card'><div class='side-status'><i style='background:#D08A00'></i>"
                    f"{ui._esc(t('{n} reactivation request(s)', n=len(reqs)))}</div>"
                    f"<div class='ss-sub'>{ui._esc(t('Answer them in Admin Panel → Accounts.'))}</div></div>",
                    unsafe_allow_html=True)


def mobile_home(user, hello, total, budget_total, pct, safe_today, all_tx, owed, owed_total, active_alerts, budget_left=0.0, days_left=1):
    """Home of the mobile version, laid out like a banking app: greeting, the month in one green card, four quick
    actions, what needs attention, the latest transactions."""
    from src import recurring
    from utils import tx_detail
    uid = user["id"]
    st.markdown(f"<div class='m-top'><div><div class='m-date'>{ui._esc(ui.full_date(date.today()))}</div>"
                f"<div class='m-hello'>{ui._esc(hello)}, {ui._esc(user['username'])}</div></div>"
                f"<div class='m-av'>{ui._esc(user['username'][:1].upper())}</div></div>", unsafe_allow_html=True)
    if st.session_state.get("tx_flash"):
        st.success(st.session_state.pop("tx_flash"))
    bar = f"<div class='h-bar'><i style='width:{max(0, min(100, pct)):.0f}%'></i></div>" if budget_total else ""
    left = ui.money(budget_left) if budget_total else "—"
    safe = ui.money(safe_today) if budget_total else "—"
    ui.link_tile("m_hero", f"<div class='hero m-hero'><div class='h-l'><div class='h-label'>{t('Spent this month')}</div>"
                 f"<div class='h-big'>{ui.money(total)}</div>{bar}<div class='m-hrow'><div>{t('Safe to spend today')}<b>{safe}</b></div>"
                 f"<div style='text-align:right'>{t('Budget left')}<b>{left}</b></div></div>"
                 + (f"<div class='m-hnote'>{ui._esc(t('= budget left ÷ {n} day(s) left this month', n=days_left))}</div>" if budget_total else "")
                 + "</div></div>", "views/5_Budget.py")
    lang = st.session_state.get("lang", "en")
    # shortcuts to everything that is not in the bottom bar (Scan already is the round button there)
    # four shortcuts drawn as HTML tiles (icon above, name under) with the usual invisible button on top
    svg = {"add": "<path d='M12 5v14M5 12h14'/>",
           "split": "<path d='M6 3v6a6 6 0 0 0 6 6h0a6 6 0 0 1 6 6M18 3v6a6 6 0 0 1-3 4.8'/><path d='M3 6l3-3 3 3M15 6l3-3 3 3'/>",
           "bills": "<rect x='3' y='5' width='18' height='16' rx='2'/><path d='M3 10h18M8 3v4M16 3v4M12 14v3l2 1'/>",
           "alerts": "<path d='M6 16V11a6 6 0 0 1 12 0v5l2 2H4z'/><path d='M10 21h4'/>"}
    with st.container(key="m_quick"):
        for key, label, page, state in [
                ("add", t("Add"), "views/2_Receipts.py", {"_view_rc_view": "manual", f"rc_view_{lang}": "manual"}),
                ("split", t("Split bill"), "views/3_Transactions.py", {"_view_tx_view": "split", f"tx_view_{lang}": "split"}),
                ("bills", t("Bills"), "views/3_Transactions.py", {"_view_tx_view": "bills", f"tx_view_{lang}": "bills"}),
                ("alerts", t("Alerts"), "views/7_Anomaly_Alerts.py", {})]:
            ui.link_tile(f"qa_{key}", f"<div class='qa'><span class='qa-ic'><svg viewBox='0 0 24 24' fill='none' stroke='currentColor' "
                                      f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{svg[key]}</svg></span>"
                                      f"<span class='qa-lb'>{ui._esc(label)}</span></div>", page, state)
    st.markdown(f"<div class='m-note'>{ui._esc(t('Reports, forecasts and categories are in the laptop version of IPECS.'))}</div>",
                unsafe_allow_html=True)

    attention = []
    for b in recurring.due_bills(uid):
        when = t("overdue") if b["overdue"] else t("due {d}", d=f"{b['due'].day} {b['due']:%b}")
        attention.append(ui.row_html(ui.badge(b["category_name"]), b["name"], f"{ui.cat_label(b['category_name'])} · {when}",
                                     ui.money(b["amount"]), flat=True))
    people = {}
    for o in owed:
        people.setdefault(o["person_name"], []).append(o)
    for name, rows in list(people.items())[:2]:
        attention.append(ui.row_html(f"<span class='tx-badge' style='background:var(--brand-soft);color:var(--brand)'>{ui._esc(name[:1].upper())}</span>",
                                     t("{name} owes you", name=name), ", ".join(r["merchant"] for r in rows),
                                     ui.money(sum(r["remaining"] for r in rows)), flat=True))
    for a in active_alerts[:2]:
        attention.append(ui.row_html(ui.badge(a["category_name"]), a["merchant"], t("Unusual for {c}", c=ui.cat_label(a["category_name"])),
                                     ui.money(a["amount"]), "", ui.pill(t("Check"), "red"), flat=True))
    if attention:
        st.markdown(ui.sec(t("Needs attention")), unsafe_allow_html=True)
        with st.container(key="card_m_attention"):
            st.markdown("".join(attention), unsafe_allow_html=True)
            if active_alerts:
                st.page_link("views/7_Anomaly_Alerts.py", label=t("Review alerts"))
    h1, h2 = st.columns([3, 1], vertical_alignment="center")
    h1.markdown(ui.sec(t("Recent")), unsafe_allow_html=True)
    with h2:
        st.page_link("views/3_Transactions.py", label=t("See all"))
    with st.container(key="card_m_recent"):
        if not all_tx:
            st.markdown(ui.empty(t("No transactions yet."), t("Scan a receipt or add an expense to get started.")),
                        unsafe_allow_html=True)
        for r in all_tx[:5]:
            tx_detail.tx_row(uid, r, "m", flat=True, show_date=True)


def dashboard():
    user = ui.require_login()
    # ADMIN DASHBOARD: what the admin has to act on - accounts, requests, is the system working, how much it is
    # used. Counts only: the admin never sees a user's transactions, amounts or shops.
    if user["role"] == "admin":
        from src import admin_accounts, admin_stats
        from src import sync_manager
        from utils import gemini_helper
        users, src = admin_accounts.list_accounts()
        reqs = admin_accounts.list_requests("pending")
        per_day = admin_stats.scans_per_day(1)
        acc = admin_stats.suggestion_accuracy()
        actions = ui.page_header(t("Dashboard"), t("What needs your attention as administrator."))
        with actions:
            with st.container(horizontal=True, horizontal_alignment="right"):
                st.page_link("views/9_Admin_Panel.py", label=t("Open Admin Panel"), icon=":material/admin_panel_settings:")
        st.markdown(ui.kpis([(t("Accounts"), len(users), "", "brand"),
                             (t("Active"), sum(1 for u in users if u["is_active"]), "", ""),
                             (t("Requests waiting"), len(reqs), "", ""),
                             (t("Receipts scanned today"), per_day.get(date.today().isoformat(), 0), "", "")]), unsafe_allow_html=True)
        c1, c2 = st.columns([3, 2], gap="medium")
        with c1:
            with st.container(key="box_activity"):
                st.markdown(ui.sec(t("How much IPECS is used (last 6 months)")), unsafe_allow_html=True)
                tx_m, rc_m = admin_stats.usage_by_month(6)
                cur = analytics.month_str(date.today())
                months = [analytics.add_months(cur, -i) for i in range(5, -1, -1)]
                short = [ui.month_label(m)[:3] + " " + m[2:4] for m in months]
                act = pd.DataFrame({"month": short * 2,
                                    "count": [tx_m.get(m, 0) for m in months] + [rc_m.get(m, 0) for m in months],
                                    "type": [t("Transactions added")] * 6 + [t("Receipts scanned")] * 6})
                fig = px.bar(act, x="month", y="count", color="type", barmode="group", labels={"month": "", "count": "", "type": ""},
                             color_discrete_sequence=[ui.CHART_COLORS[0], ui.CHART_COLORS[1]])
                fig.update_layout(height=270, legend=dict(orientation="h", y=1.15), margin=dict(t=10, b=5), bargap=0.35)
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
                st.caption(t("Counts of all users together. A sudden drop to zero usually means login, scanning or sync is broken."))
        with c2:
            with st.container(key="box_todo"):
                st.markdown(ui.sec(t("Needs your action")), unsafe_allow_html=True)
                rows = []
                for r in reqs[:4]:
                    rows.append(ui.row_html("", t("{u} asks to be reactivated", u=r["username"]), ui.local_time(r["created_at"]),
                                            "", "", ui.pill(t("Waiting"), "amber"), flat=True))
                if not gemini_helper.is_configured():
                    rows.append(ui.row_html("", "Gemini", t("No API key: receipt scanning is off"), "", "", ui.pill(t("Fix"), "red"), flat=True))
                if not sync_manager.is_configured():
                    rows.append(ui.row_html("", "Supabase", t("No key: accounts and the phone version cannot sync"), "", "", ui.pill(t("Fix"), "red"), flat=True))
                st.markdown("".join(rows) if rows else ui.empty(t("All clear."), t("No requests and no setup problems.")),
                            unsafe_allow_html=True)
                if reqs:
                    st.page_link("views/9_Admin_Panel.py", label=t("Answer requests"))
        c3, c4 = st.columns(2, gap="medium")
        with c3:
            with st.container(key="box_accuracy"):
                st.markdown(ui.sec(t("Category suggestions kept")), unsafe_allow_html=True)
                if not acc["total"]:
                    st.markdown(ui.empty(t("No data yet."), t("Fills in as users save transactions with the suggested category.")),
                                unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class='kpi-v' style='font-size:2rem'>{acc['kept'] / acc['total'] * 100:.0f}%</div>"
                                f"<div class='tx-sub'>{ui._esc(t('{k} of {n} suggested categories were kept. When many are corrected, retrain in Admin Panel → Classifier.', k=acc['kept'], n=acc['total']))}</div>",
                                unsafe_allow_html=True)
        with c4:
            with st.container(key="box_users"):
                st.markdown(ui.sec(t("Newest accounts")), unsafe_allow_html=True)
                newest = sorted(users, key=lambda u: u["created_at"] or "", reverse=True)[:5]
                if not newest:
                    st.markdown(ui.empty(t("No users found.")), unsafe_allow_html=True)
                for u in newest:
                    st.markdown(ui.row_html(f"<span class='tx-badge' style='background:var(--brand);border-radius:50%;width:2rem;height:2rem;flex:0 0 2rem'>"
                                            f"{ui._esc(u['username'][:1].upper())}</span>", u["username"], ui.local_time(u["created_at"]),
                                            "", "", ui.pill(t("Active"), "green") if u["is_active"] else ui.pill(t("Deactivated"), "grey"),
                                            flat=True), unsafe_allow_html=True)
        return

    # USER DASHBOARD: first collect the numbers, then draw: header -> hero -> number tiles -> charts -> lists
    from utils import tx_detail
    uid = user["id"]
    month = analytics.month_str(date.today())
    summary = analytics.monthly_summary(uid, month)
    total = float(summary["total"].sum()) if not summary.empty else 0.0
    last_m = analytics.add_months(month, -1)
    last_sum = analytics.monthly_summary(uid, last_m)
    last_total = float(last_sum["total"].sum()) if not last_sum.empty else 0.0
    all_tx = db.get_transactions(uid)
    bva = analytics.budget_vs_actual(uid, month)
    pace = analytics.budget_pace(uid, month)
    budget_total = float(bva["budget"].sum()) if not bva.empty else 0.0
    budget_spent = float(bva["actual"].sum()) if not bva.empty else 0.0          # only categories that have a budget
    budget_left = float(bva["remaining"].clip(lower=0).sum()) if not bva.empty else 0.0
    unbudgeted = max(total - budget_spent, 0.0)                                  # spending in categories with no budget
    pct = (bva["actual"].sum() / budget_total * 100) if budget_total > 0 else None
    month_last = date.fromisoformat(analytics.month_bounds(month)[1])
    days_left = (month_last - date.today()).days + 1
    safe_today = float(pace["safe_per_day"].sum()) if not pace.empty else 0.0
    active_alerts = db.get_alerts(uid, "active")
    owed = db.get_splits(uid, settled=False)
    owed_total = round(sum(o["remaining"] for o in owed), 2)
    next_month = fc.target_month()
    forecasts = db.get_forecasts(uid, next_month)

    hour = __import__("datetime").datetime.now().hour
    hello = t("Good morning") if hour < 12 else t("Good afternoon") if hour < 18 else t("Good evening")
    if IS_MOBILE:
        return mobile_home(user, hello, total, budget_total, pct, safe_today, all_tx, owed, owed_total, active_alerts, budget_left, days_left)
    actions = ui.page_header(f"{hello}, {user['username']}",
                             t("{d} · {n} day(s) left this month", d=ui.full_date(date.today()), n=days_left))
    with actions:
        with st.container(horizontal=True, horizontal_alignment="right"):
            if st.button(t("Scan a receipt"), icon=":material/photo_camera:", key="dash_scan"):
                ui.go_scan()
            if st.button(t("Add expense"), type="primary", icon=":material/add:", key="dash_add"):
                ui.go_manual_entry()
    if st.session_state.get("tx_flash"):
        st.success(st.session_state.pop("tx_flash"))
    ui.bill_reminders(uid, "dash")

    # HERO: spent this month (with the budget bar) | safe to spend today
    if budget_total:
        bar = f"<div class='h-bar'><i style='width:{max(0, min(100, pct)):.0f}%'></i></div>"
        note = t("{s} of {b} budgeted", s=ui.money(budget_spent), b=ui.money(budget_total))
        if unbudgeted > 0.005:
            note += " · " + t("{x} in categories with no budget", x=ui.money(unbudgeted))
        safe_note = (t("{l} budget left ÷ {n} day(s) left (until {d}).", l=ui.money(budget_left), n=days_left,
                       d=ui.local_date(month_last)) if safe_today > 0.005 else t("This month's budgets are used up."))
        safe_val = ui.money(safe_today)
    else:
        bar, note = "", t("No monthly budget set yet.")
        safe_val, safe_note = "—", t("Set a monthly budget to see how much you can spend each day.")
    hero = (f"<div class='hero'><div class='h-l'><div class='h-label'>{t('Spent this month')}</div>"
            f"<div class='h-big'>{ui.money(total)}</div>{bar}<div class='h-note' style='margin-top:.5rem'>{ui._esc(note)}</div></div>"
            f"<div class='h-r'><div class='h-label'>{t('Safe to spend today')}</div><div class='h-mid'>{safe_val}</div>"
            f"<div class='h-note'>{ui._esc(safe_note)}</div></div></div>")
    ui.link_tile("hero", hero, "views/5_Budget.py")

    # number tiles: each opens the page where the number comes from
    lang = st.session_state.get("lang", "en")
    tiles = [
        ("t_budget", (t("Budget left"), ui.money(budget_left) if budget_total else "—",
                      ui._esc(t("of {b}", b=ui.money(budget_total))) if budget_total else ui._esc(t("No budget set")), ""),
         "views/5_Budget.py", None),
        ("t_last", (t("Last month"), ui.money(last_total), ui._esc(ui.month_label(last_m)), ""), "views/6_Reports.py"
         if not IS_MOBILE else "views/3_Transactions.py", None),
        ("t_owed", (t("Friends owe you"), ui.money(owed_total), ui._esc(t("{n} unpaid split(s)", n=len(owed))) if owed else
                    ui._esc(t("nothing owed")), ""),
         "views/3_Transactions.py", {"_view_tx_view": "split", f"tx_view_{lang}": "split"}),
        ("t_alerts", (t("Unusual spending"), len(active_alerts),
                      ui._esc(t("alerts to review")) if active_alerts else ui._esc(t("all clear")), ""),
         "views/7_Anomaly_Alerts.py", None),
    ]
    cols = st.columns(4, gap="small")
    for col, (key, tile, page, state) in zip(cols, tiles):
        with col:
            ui.link_tile(key, ui.kpis([tile]).replace("class='kpis'", "class='kpis one'"), page, state)

    def recent_box(n=6):
        with st.container(key="box_recent"):
            h1, h2 = st.columns([3, 1], vertical_alignment="center")
            h1.markdown(ui.sec(t("Recent transactions")), unsafe_allow_html=True)
            with h2:
                st.page_link("views/3_Transactions.py", label=t("See all"))
            if not all_tx:
                st.markdown(ui.empty(t("No transactions yet."), t("Scan a receipt or add an expense to get started.")),
                            unsafe_allow_html=True)
            for r in all_tx[:n]:
                tx_detail.tx_row(uid, r, "d", flat=True, show_date=True)

    def budget_box():
        with st.container(key="box_budgets"):
            h1, h2 = st.columns([3, 1], vertical_alignment="center")
            h1.markdown(ui.sec(t("Budgets")), unsafe_allow_html=True)
            with h2:
                st.page_link("views/5_Budget.py", label=t("Manage"))
            st.markdown(ui.budget_rows(pace), unsafe_allow_html=True)

    if IS_MOBILE:                               # the mobile version: a phone app home (see mobile_home)
        return

    c1, c2 = st.columns([3, 2], gap="medium")
    with c1:
        with st.container(key="box_trend"):
            st.markdown(ui.sec(t("Spending, last 6 months")), unsafe_allow_html=True)
            trend = analytics.monthly_totals(uid, 6)
            trend["label"] = trend["month"].map(lambda m_: ui.month_label(m_)[:3] + " " + m_[2:4])
            fig = px.bar(trend, x="label", y="total", labels={"label": "", "total": ""},
                         color_discrete_sequence=[ui.CHART_COLORS[0]])
            fig.update_traces(marker_line_width=0, hovertemplate="RM %{y:,.2f}<extra></extra>")
            fig.update_layout(height=260, margin=dict(t=8, b=8, l=8, r=8), bargap=0.45)
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with c2:
        with st.container(key="box_breakdown"):
            st.markdown(ui.sec(t("Where it went this month")), unsafe_allow_html=True)
            if summary.empty:
                st.markdown(ui.empty(t("Nothing spent yet this month.")), unsafe_allow_html=True)
            else:
                s2 = summary.copy()
                s2["label"] = s2["category_name"].map(ui.cat_label)
                fig = px.pie(s2, names="label", values="total", hole=0.62, color="label",
                             color_discrete_map={ui.cat_label(n_): ui.cat_colour(n_) for n_ in s2["category_name"]})
                fig.update_traces(textinfo="none", hovertemplate="%{label}: RM %{value:,.2f}<extra></extra>")
                fig.update_layout(height=200, margin=dict(t=0, b=0, l=0, r=0), showlegend=False)
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
                rows = "".join(f"<div class='lg-row'><span class='lg-n' style='width:60%'><span class='lg-dot' "
                               f"style='background:{ui.cat_colour(r_['category_name'])}'></span>{ui._esc(ui.cat_label(r_['category_name']))}</span>"
                               f"<span class='lg-b lg-dim'>{r_['total'] / total * 100:.0f}%</span><span class='lg-v'>{ui.money(r_['total'])}</span></div>"
                               for _, r_ in summary.head(4).iterrows())
                st.markdown(rows, unsafe_allow_html=True)

    a1, a2 = st.columns([3, 2], gap="medium")
    with a1:
        recent_box()
    with a2:
        budget_box()
        with st.container(key="box_look"):
            st.markdown(ui.sec(t("Needs attention")), unsafe_allow_html=True)
            items = []
            for a in active_alerts[:3]:
                kind = t("unusually large for {c}") if (a["z_score"] or 0) > 0 else t("unusually small for {c}")
                items.append(f"<div class='lg-alert'><b>{ui._esc(a['merchant'])}</b> · {ui.money(a['amount'])} · "
                             f"{ui._esc(kind.format(c=ui.cat_label(a['category_name'])))}</div>")
            if owed:
                items.append(f"<div class='lg-alert'>{ui._esc(t('Friends owe you {x} ({n} unpaid split(s)).', x=ui.money(owed_total), n=len(owed)))}</div>")
            if forecasts:
                items.append(f"<div class='lg-alert'>{ui._esc(t('Forecast for {m}: {x}.', m=ui.month_label(next_month), x=ui.money(sum(f_['forecast_amount'] for f_ in forecasts))))}</div>")
            for tip in analytics.insight_tips(uid)[:2]:
                items.append(f"<div class='lg-alert'>{ui._esc(tip)}</div>")
            st.markdown("".join(items) if items else ui.empty(t("All clear."), t("Nothing unusual this month.")),
                        unsafe_allow_html=True)
            if active_alerts:
                st.page_link("views/7_Anomaly_Alerts.py", label=t("Review alerts"))


# ----------------------------------------------------------------------------- navigation
# Laptop = full version (all modules + Admin Panel). Mobile (hosted) = lighter version, no administrator.
user = st.session_state.get("user")
if user and user["role"] == "admin" and IS_MOBILE:      # safety net: the admin can only work on the laptop
    st.session_state.pop("user", None)
    user = None
account_page = st.Page("views/1_Account.py", title=t("Account"))
if not user:
    # the login page also answers the addresses of the other pages (e.g. /Account after logging out, an old
    # bookmark, or a tab left open while the server restarted), so Streamlit never shows "Page not found"
    login_title = t("Login / Register")
    pages = [st.Page("views/1_Account.py", title=login_title, url_path="login", default=True)] + \
            [st.Page("views/1_Account.py", title=login_title, url_path=u)
             for u in ("Account", "dashboard", "Receipts", "Transactions", "Budget", "Forecast", "Reports",
                       "Anomaly_Alerts", "Categories", "Sync_Status", "Admin_Panel")]
else:
    pages = [st.Page(dashboard, title=t("Dashboard"), url_path="dashboard", default=True), account_page]
    if user["role"] == "admin":
        pages.append(st.Page("views/9_Admin_Panel.py", title=t("Admin Panel")))
    else:
        user_pages = [("views/2_Receipts.py", t("Receipts")), ("views/3_Transactions.py", t("Transactions")),
                      ("views/5_Budget.py", t("Budgets")), ("views/8_Forecast.py", t("Forecast")),
                      ("views/6_Reports.py", t("Reports")), ("views/7_Anomaly_Alerts.py", t("Anomaly Alerts")),
                      ("views/4_Categories.py", t("Categories"))]
        # phone = light companion: the laptop-only pages are not registered at all, so they cannot be opened
        pages += [st.Page(p_, title=n_) for p_, n_ in user_pages if not (IS_MOBILE and p_ in _LAPTOP_ONLY)]
        # synchronisation is part of the system, not a module: it runs in the background (ui.run_auto_sync)
        # and its state is shown in the sidebar card, so it has no page of its own
nav = st.navigation(pages, position="hidden")      # our own sidebar menu is drawn below
ui.HOME_PAGE = pages[0]
if user and st.session_state.pop("_goto_dashboard", False):
    st.switch_page(pages[0])

# ----------------------------------------------------------------------------- sidebar
_NAV_ICONS = {"dashboard": "space_dashboard", "Receipts": "receipt_long", "Transactions": "swap_horiz",
              "Budget": "account_balance_wallet", "Forecast": "trending_up", "Reports": "bar_chart",
              "Anomaly_Alerts": "notifications", "Categories": "sell", "Admin_Panel": "admin_panel_settings",
              "Sync_Status": "cloud_sync"}


def nav_item(page, label=None):
    """Menu entry with an icon; the current page is highlighted (light green with a bar on the left)."""
    label = label or page.title
    icon = f":material/{_NAV_ICONS.get(page.url_path, 'circle')}:"
    if page.title == nav.title:
        with st.container(key="nav_active"):
            st.page_link(page, label=label, icon=icon)
    else:
        st.page_link(page, label=label, icon=icon)


# logged out (login page): no sidebar at all - the login page has its own brand panel.
# Mobile version: no sidebar either - a bar at the bottom of the screen, like a phone app (mobile_nav below).
with (st.sidebar if user and not IS_MOBILE else st.container(key="nosidebar")):
    st.markdown(ui.sidebar_brand(), unsafe_allow_html=True)
    if user:
        initial = user["username"][:1].upper()
        on_account = (nav.title == account_page.title)
        with st.container(key="profilebox"):
            st.markdown(
                f"<div class='profile-card{' profile-active' if on_account else ''}'>"
                f"<div class='profile-avatar'>{initial}</div>"
                f"<div><div class='profile-name'>{user['username']}</div>"
                f"<div class='profile-role'>{user['role']}</div></div></div>", unsafe_allow_html=True)
            st.page_link(account_page, label=t("Account"))
        st.divider()
        # grouped menu: daily work first, then planning, then checking
        groups = {"Budget": "Plan", "Forecast": "Plan", "Reports": "Plan",
                  "Anomaly_Alerts": "Check", "Categories": "Check"}
        shown_group = None
        for p_ in pages:
            if p_.title == account_page.title:
                continue
            g = groups.get(p_.url_path)
            if g and g != shown_group:
                st.markdown(f"<div class='nav-sec'>{t(g)}</div>", unsafe_allow_html=True)
                shown_group = g
            nav_item(p_)
        st.divider()
        online = ui.online_status()               # receipt scanning (Gemini) and sync need the internet
        sync_line = ""
        if user["role"] != "admin":
            ui.run_auto_sync(user["id"])
            cloud_mode.push_now(user["id"])          # cloud: save changes to Supabase immediately
            sc = db.sync_counts(user["id"])
            if sc["pending"]:
                sync_line = t("{p} change(s) waiting to sync", p=sc["pending"])
            elif sc["last_sync"]:
                sync_line = t("All changes synced · {when}", when=ui.local_time(sc["last_sync"]))
            else:
                sync_line = t("Not synced yet")
            sync_line = f"<div class='ss-sub'>{sync_line}</div>"
        st.markdown(f"<div class='side-card'><div class='side-status'><i style='background:{'#22A06B' if online else '#C2410C'}'></i>"
                    f"{t('Online') if online else t('Offline')}</div><div class='ss-sub'>"
                    f"{t('Scanning and sync available') if online else t('Use manual entry; changes sync later')}</div>{sync_line}</div>",
                    unsafe_allow_html=True)
        if user["role"] != "admin" and not cloud_mode.enabled() and online:
            if st.button(t("Sync now"), key="side_sync", type="tertiary", icon=":material/sync:"):
                with st.spinner(t("Synchronising...")):
                    ui.run_auto_sync(user["id"], force=True)
                st.rerun()
        if user["role"] == "admin":
            admin_watch()
    if user and st.button(t("Log out"), width="stretch", icon=":material/logout:"):
        ui.logout()

def mobile_nav():
    """Phone app style bar at the bottom: Home · Transactions · (Scan) · Budgets · Account."""
    by_path = {p_.url_path: p_ for p_ in pages}
    items = [("dashboard", t("Home"), "home"), ("Transactions", t("Transactions"), "swap_horiz"), ("scan", t("Scan"), None),
             ("Budget", t("Budgets"), "account_balance_wallet"), ("Account", t("Account"), "person")]
    with st.container(key="mnav", horizontal=True):
        for path, label, icon in items:
            if path == "scan":
                with st.container(key="mnav_scan" + ("_on" if nav.title == t("Receipts") else "")):
                    if st.button(label, key="mnav_scan_btn", icon=":material/document_scanner:"):
                        st.session_state["_view_rc_view"] = "ocr"
                        st.session_state[f"rc_view_{st.session_state.get('lang', 'en')}"] = "ocr"
                        st.switch_page(by_path["Receipts"])
                continue
            # the Home page is the default page, whose address is empty, so it is taken from the list directly
            page = pages[0] if path == "dashboard" else by_path.get(path) or (account_page if path == "Account" else None)
            if page is None:
                continue
            on = page.title == nav.title
            with st.container(key=f"mnav_{path.lower()}" + ("_on" if on else "")):
                st.page_link(page, label=label, icon=f":material/{icon}:")


if user and IS_MOBILE and user["role"] != "admin":
    st.markdown("<style>" + ui.MOBILE_CSS + "</style>", unsafe_allow_html=True)
    mobile_nav()


def _keep_language():
    """Clicking the selected language again would leave none selected: keep the previous one."""
    if st.session_state.get("lang_choice") is None:
        st.session_state["lang_choice"] = st.session_state.get("_lang_prev", "EN")
    st.session_state["_lang_prev"] = st.session_state["lang_choice"]


# language switch: pinned to the top right next to the app menu (theme is in that menu), not in the sidebar
with st.container(key="langbar"):
    st.segmented_control(t("Language"), ["EN", "BM"], key="lang_choice", on_change=_keep_language,
                         label_visibility="collapsed")

nav.run()
if user and user["role"] != "admin":
    cloud_mode.push_now(user["id"])
