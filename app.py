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
# pages that only exist in the laptop (full) version
_LAPTOP_ONLY = {"views/4_Categories.py", "views/6_Reports.py", "views/8_Forecast.py", "views/10_Sync_Status.py"}


def page_link(path, **kw):
    """st.page_link that skips links to laptop-only pages when this is the mobile version."""
    if IS_MOBILE and path in _LAPTOP_ONLY:
        return
    st.page_link(path, **kw)


def mobile_home(user, hello, total, budget_total, pct, safe_today, all_tx, owed, owed_total, active_alerts):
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
    left = ui.money(max(budget_total - total, 0)) if budget_total else "—"
    safe = ui.money(safe_today) if budget_total else "—"
    ui.link_tile("m_hero", f"<div class='hero m-hero'><div class='h-l'><div class='h-label'>{t('Spent this month')}</div>"
                 f"<div class='h-big'>{ui.money(total)}</div>{bar}<div class='m-hrow'><div>{t('Safe to spend today')}<b>{safe}</b></div>"
                 f"<div style='text-align:right'>{t('Budget left')}<b>{left}</b></div></div></div></div>", "views/5_Budget.py")
    lang = st.session_state.get("lang", "en")
    with st.container(key="m_quick", horizontal=True):
        for key, label, icon, page, state in [
                ("scan", t("Scan"), "document_scanner", "views/2_Receipts.py", {"_view_rc_view": "ocr", f"rc_view_{lang}": "ocr"}),
                ("add", t("Add"), "add", "views/2_Receipts.py", {"_view_rc_view": "manual", f"rc_view_{lang}": "manual"}),
                ("split", t("Split bill"), "call_split", "views/3_Transactions.py", {"_view_tx_view": "split", f"tx_view_{lang}": "split"}),
                ("bills", t("Bills"), "event_repeat", "views/3_Transactions.py", {"_view_tx_view": "bills", f"tx_view_{lang}": "bills"})]:
            with st.container(key=f"qa_{key}"):
                if st.button(label, key=f"qa_btn_{key}", icon=f":material/{icon}:"):
                    for k, v in state.items():
                        st.session_state[k] = v
                    st.switch_page(page)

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
    # ADMIN DASHBOARD: 4 number cards, suggestion accuracy, activity chart, OCR engines, newest users, latest alerts
    if user["role"] == "admin":
        users = [u for u in db.list_users() if u["role"] == "user"]
        actions = ui.page_header(t("Dashboard"), t("System overview for the administrator."))
        with actions:
            with st.container(horizontal=True, horizontal_alignment="right"):
                st.page_link("views/9_Admin_Panel.py", label=t("Open Admin Panel"), icon=":material/admin_panel_settings:")
        st.markdown(ui.kpis([(t("Total users"), len(users), "", "brand"),
                             (t("Total transactions"), db.count_transactions_all(), "", ""),
                             (t("Receipts uploaded"), db.count_receipts_all(), "", ""),
                             (t("Active anomaly alerts"), db.count_active_alerts_all(), "", "")]), unsafe_allow_html=True)

        acc = db.classifier_accuracy()
        c1, c2 = st.columns([3, 2], gap="medium")
        with c1:
            with st.container(key="box_activity"):
                st.markdown(ui.sec(t("Activity, last 6 months")), unsafe_allow_html=True)
                tx_m, rc_m = db.activity_by_month()
                cur = analytics.month_str(date.today())
                months = [analytics.add_months(cur, -i) for i in range(5, -1, -1)]
                short = [ui.month_label(m)[:3] + " " + m[2:4] for m in months]
                act = pd.DataFrame({"month": short * 2,
                                    "count": [tx_m.get(m, 0) for m in months] + [rc_m.get(m, 0) for m in months],
                                    "type": [t("Transactions")] * 6 + [t("Receipts")] * 6})
                fig = px.bar(act, x="month", y="count", color="type", barmode="group", labels={"month": "", "count": "", "type": ""},
                             color_discrete_sequence=[ui.CHART_COLORS[0], ui.CHART_COLORS[1]])
                fig.update_layout(height=270, legend=dict(orientation="h", y=1.15), margin=dict(t=10, b=5), bargap=0.35)
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        with c2:
            with st.container(key="box_cats_all"):
                cur_m = analytics.month_str(date.today())
                st.markdown(ui.sec(t("Spending by category · {m}", m=ui.month_label(cur_m))), unsafe_allow_html=True)
                tx_all = pd.DataFrame(db.get_transactions())
                if not tx_all.empty:
                    tx_all = tx_all[tx_all["date"].astype(str).str[:7] == cur_m]
                if tx_all.empty:
                    st.markdown(ui.empty(t("No spending recorded this month.")), unsafe_allow_html=True)
                else:
                    by = tx_all.groupby("category_name")["amount"].sum().reset_index().sort_values("amount", ascending=False)
                    tot = float(by["amount"].sum())
                    st.markdown("".join(
                        f"<div class='lg-row'><span class='lg-n' style='width:55%'><span class='lg-dot' style='background:{ui.cat_colour(r_['category_name'])}'></span>"
                        f"{ui._esc(ui.cat_label(r_['category_name']))}</span><span class='lg-b'><span class='lg-bar'><i style='width:{r_['amount'] / tot * 100:.0f}%;"
                        f"background:{ui.cat_colour(r_['category_name'])}'></i></span></span><span class='lg-v'>{ui.money(r_['amount'])}</span></div>"
                        for _, r_ in by.head(7).iterrows()), unsafe_allow_html=True)

        c3, c4, c5 = st.columns(3, gap="medium")
        with c3:
            with st.container(key="box_accuracy"):
                st.markdown(ui.sec(t("Category suggestions kept")), unsafe_allow_html=True)
                if not acc["total"]:
                    st.markdown(ui.empty(t("No data yet."), t("Fills in as users save transactions with the suggested category.")),
                                unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class='kpi-v' style='font-size:2rem'>{acc['kept'] / acc['total'] * 100:.0f}%</div>"
                                f"<div class='tx-sub'>{ui._esc(t('{k} of {n} suggested categories were kept.', k=acc['kept'], n=acc['total']))}</div>",
                                unsafe_allow_html=True)
                    for c_ in acc["corrections"][:3]:
                        st.markdown(ui.row_html("", f"{ui.cat_label(c_['suggested'])} → {ui.cat_label(c_['chosen'])}", "",
                                                t("{n} time(s)", n=c_["times"]), flat=True), unsafe_allow_html=True)
        with c4:
            with st.container(key="box_users"):
                st.markdown(ui.sec(t("Newest users")), unsafe_allow_html=True)
                newest = sorted(users, key=lambda u: u["created_at"] or "", reverse=True)[:5]
                if not newest:
                    st.markdown(ui.empty(t("No users found.")), unsafe_allow_html=True)
                for u in newest:
                    st.markdown(ui.row_html(f"<span class='tx-badge' style='background:var(--brand);border-radius:50%;width:2rem;height:2rem;flex:0 0 2rem'>"
                                            f"{ui._esc(u['username'][:1].upper())}</span>", u["username"], ui.local_time(u["created_at"], False),
                                            t("{n} transaction(s)", n=u["tx_count"]), "",
                                            "" if u["is_active"] else ui.pill(t("Deactivated"), "grey"), flat=True), unsafe_allow_html=True)
        with c5:
            with st.container(key="box_admin_alerts"):
                st.markdown(ui.sec(t("Latest anomaly alerts")), unsafe_allow_html=True)
                alerts = db.recent_alerts_all(5)
                if not alerts:
                    st.markdown(ui.empty(t("All clear."), t("No active anomaly alerts.")), unsafe_allow_html=True)
                for a_ in alerts:
                    st.markdown(ui.row_html(ui.badge(a_["category_name"]), a_["merchant"].title(), f"{a_['username']} · {ui.cat_label(a_['category_name'])}",
                                            ui.money(a_["amount"]), f"Z {a_['z_score']:.2f}", "", flat=True), unsafe_allow_html=True)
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
        return mobile_home(user, hello, total, budget_total, pct, safe_today, all_tx, owed, owed_total, active_alerts)
    actions = ui.page_header(f"{hello}, {user['username']}",
                             t("{d} · {n} day(s) left this month", d=ui.full_date(date.today()), n=days_left))
    with actions:
        with st.container(horizontal=True, horizontal_alignment="right"):
            st.page_link("views/2_Receipts.py", label=t("Scan a receipt"), icon=":material/photo_camera:")
            if st.button(t("Add expense"), type="primary", icon=":material/add:", key="dash_add"):
                ui.go_manual_entry()
    if st.session_state.get("tx_flash"):
        st.success(st.session_state.pop("tx_flash"))
    ui.bill_reminders(uid, "dash")

    # HERO: spent this month (with the budget bar) | safe to spend today
    if budget_total:
        bar = f"<div class='h-bar'><i style='width:{max(0, min(100, pct)):.0f}%'></i></div>"
        note = t("{p:.0f}% of your {b} budget", p=pct, b=ui.money(budget_total))
        safe_note = (t("Spend at most this each day and every budget lasts until {d}.", d=ui.local_date(month_last))
                     if safe_today > 0.005 else t("This month's budgets are used up."))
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
        ("t_budget", (t("Budget left"), ui.money(max(budget_total - total, 0)) if budget_total else "—",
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
sync_page = None
if not user:
    pages = [st.Page("views/1_Account.py", title=t("Login / Register"))]
else:
    pages = [st.Page(dashboard, title=t("Dashboard"), url_path="dashboard", default=True), account_page]
    if user["role"] == "admin":
        pages.append(st.Page("views/9_Admin_Panel.py", title=t("Admin Panel")))
    elif IS_MOBILE:
        pages += [st.Page("views/2_Receipts.py", title=t("Receipts")),
                  st.Page("views/3_Transactions.py", title=t("Transactions")),
                  st.Page("views/5_Budget.py", title=t("Budgets")),
                  st.Page("views/7_Anomaly_Alerts.py", title=t("Anomaly Alerts"))]
    else:
        pages += [st.Page("views/2_Receipts.py", title=t("Receipts")),
                  st.Page("views/3_Transactions.py", title=t("Transactions")),
                  st.Page("views/5_Budget.py", title=t("Budgets")),
                  st.Page("views/8_Forecast.py", title=t("Forecast")),
                  st.Page("views/6_Reports.py", title=t("Reports")),
                  st.Page("views/7_Anomaly_Alerts.py", title=t("Anomaly Alerts")),
                  st.Page("views/4_Categories.py", title=t("Categories"))]
        # synchronisation is part of the system (not a module): its status page sits apart from the module menu
        sync_page = st.Page("views/10_Sync_Status.py", title=t("Sync Status"))
        pages.append(sync_page)
nav = st.navigation(pages, position="hidden")      # our own sidebar menu is drawn below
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
            if p_.title in (account_page.title, sync_page.title if sync_page else None):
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
            sync_line = (f"<div class='ss-sub'>{t('Sync: {p} pending · {c} conflict(s)', p=sc['pending'], c=sc['conflict'])}</div>")
        st.markdown(f"<div class='side-card'><div class='side-status'><i style='background:{'#22A06B' if online else '#C2410C'}'></i>"
                    f"{t('Online') if online else t('Offline')}</div><div class='ss-sub'>"
                    f"{t('Scanning and sync available') if online else t('Use manual entry; changes sync later')}</div>{sync_line}</div>",
                    unsafe_allow_html=True)
        if sync_page:
            nav_item(sync_page, t("Sync Status"))
    if user and st.button(t("Log out"), width="stretch", icon=":material/logout:"):
        keep = {k: st.session_state.get(k) for k in ("lang_choice", "_lang_prev")}
        st.session_state.clear()
        st.session_state.update(keep)
        st.rerun()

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
