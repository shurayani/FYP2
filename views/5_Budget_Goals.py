"""Module 5: Budget and Savings Goal Management - monthly budget limits per category (with spending pace and a
safe amount per day), savings goals (target, date, progress, amount needed per month) and budget history."""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from src import analytics, db_manager as db
from utils import ui
from utils.i18n import t

user = ui.require_login()
uid = user["id"]
st.title(f"{t('Budget and Savings Goals')}")

cats = ui.category_map(uid)
_view = ui.view_switcher("bg_view", {"current": t("Monthly budgets"), "savings": t("Savings goals"),
                                     "history": t("History")}, "current")

if _view == "current":
    months = ui.month_options(12, 1)
    month = st.selectbox(t("Month"), months, index=months.index(analytics.month_str(date.today())))

    with st.form("budget_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([3, 2, 1])
        cat = c1.selectbox(t("Category"), list(cats.keys()))
        bud_n = st.session_state.setdefault("bud_n", 0)
        with c2:
            amt = ui.money_input(t("Monthly budget (RM)"), value=0.0, key=f"bud_a_{bud_n}")
        go = c3.form_submit_button(t("Save goal"), type="primary")
    if go:
        if amt <= 0:
            st.error(t("Budget must be greater than zero."))
        else:
            db.upsert_budget(uid, cats[cat], month, amt)
            st.success(t("Budget goal saved."))
            st.session_state["bud_n"] = bud_n + 1
            st.rerun()

    bva = analytics.budget_pace(uid, month)
    if bva.empty:
        st.info(t("No budget goals for this month yet."))
    else:
        # overall bar first, then one box per budgeted category
        tb, ta = bva["budget"].sum(), bva["actual"].sum()
        pct = ta / tb * 100 if tb else 0
        st.markdown(f"**{t('Overall budget')}**: {ui.money(ta)} / {ui.money(tb)} ({pct:.0f}%)")
        st.markdown(ui.progress_bar(pct, analytics.progress_colour(pct)), unsafe_allow_html=True)
        st.write("")
        for _, b in bva.iterrows():
            with st.container(border=True):
                h1, h2 = st.columns([3, 2])
                h1.markdown(f"**{ui.cat_label(b['category_name'])}**")
                h2.caption(f"{t('Remaining')}: {ui.money(b['remaining'])}")
                st.markdown(ui.progress_bar(b["pct"], analytics.progress_colour(b["pct"])), unsafe_allow_html=True)
                st.caption(f"{t('Spent')} {ui.money(b['actual'])} / {t('Budget')} {ui.money(b['budget'])} · {b['pct']:.0f}%")
                if b["days_left"] is not None and not pd.isna(b["days_left"]):     # current month: spending pace
                    if b["over_on"] == "now":
                        st.markdown(f":red[{t('Over budget by {x}. Stop spending in this category for this month.', x=ui.money(b['actual'] - b['budget']))}]")
                    else:
                        st.markdown(t("Safe to spend: **{x} per day** for the next {n} day(s).",
                                      x=ui.money(b["safe_per_day"]), n=int(b["days_left"])))
                        if b["over_on"] not in (None, "now") and not isinstance(b["over_on"], float):
                            st.markdown(f":orange[{t('At your current pace you will pass this budget on {d}.', d=ui.local_date(b['over_on']))}]")
                e1, e2, e3 = st.columns([2, 1, 1])
                with e1:
                    new_amt = ui.money_input("", value=float(b["budget"]), key=f"ba_{b['budget_id']}")
                if e2.button(t("Update"), key=f"bu_{b['budget_id']}"):
                    if new_amt > 0:
                        db.update_budget(b["budget_id"], uid, new_amt)
                    st.rerun()
                if e3.button(t("Remove"), key=f"bd_{b['budget_id']}"):
                    db.delete_budget(b["budget_id"], uid)
                    st.rerun()

# ------------------------------------------------------------------ savings goals
if _view == "savings":
    st.caption(t("Save towards something you want, for example a laptop, a trip or emergency money."))
    with st.form("goal_form"):
        g_n = st.session_state.setdefault("goal_n", 0)
        c1, c2, c3 = st.columns([3, 2, 2])
        g_name = c1.text_input(t("Goal name"), key=f"g_name_{g_n}", placeholder=t("e.g. New laptop"))
        with c2:
            g_amt = ui.money_input(t("Target amount (RM)"), value=0.0, key=f"g_amt_{g_n}")
        g_date = c3.date_input(t("Target date"), value=date(date.today().year + 1, date.today().month, 1),
                               min_value=date.today(), key=f"g_date_{g_n}")
        g_go = st.form_submit_button(t("Create goal"), type="primary")
    if g_go:
        if len(g_name.strip()) < 2 or g_amt <= 0:
            st.error(t("Please give the goal a name and a target greater than zero."))
        else:
            db.add_goal(uid, g_name, g_amt, g_date)
            st.session_state["goal_n"] = g_n + 1
            st.rerun()

    goals = db.get_goals(uid)
    if not goals:
        st.info(t("No savings goals yet."))
    last_month = analytics.add_months(analytics.month_str(date.today()), -1)
    leftover = analytics.unused_budget(uid, last_month)
    for g in goals:
        plan = analytics.goal_plan(g)
        with st.container(border=True):
            h1, h2 = st.columns([3, 2])
            h1.markdown(f"**{g['name']}**" + ("  ✅" if plan["done"] else ""))
            h2.caption(f"{t('Target date')}: {ui.local_date(date.fromisoformat(g['target_date'][:10]))}")
            st.markdown(ui.progress_bar(plan["pct"], "#2e9e5b" if plan["done"] else "#2F6DB5"), unsafe_allow_html=True)
            st.caption(f"{ui.money(g['saved_amount'])} / {ui.money(g['target_amount'])} · {plan['pct']:.0f}%")
            if plan["done"]:
                st.success(t("Goal reached. Well done!"))
            elif plan["overdue"]:
                st.warning(t("The target date has passed. {x} still to go - choose a new date or keep saving.",
                             x=ui.money(plan["remaining"])))
            else:
                st.markdown(t("Save **{x} per month** for {n} month(s) to reach it on time.",
                              x=ui.money(plan["per_month"]), n=plan["months_left"]))
            a1, a2, a3 = st.columns([2, 1, 1])
            with a1:
                put = ui.money_input(t("Amount (RM)"), value=0.0, key=f"g_put_{g['id']}")
            if a2.button(t("Add money"), key=f"g_add_{g['id']}") and put > 0:
                db.add_to_goal(g["id"], uid, put)
                st.rerun()
            if a3.button(t("Delete"), key=f"g_del_{g['id']}"):
                db.delete_goal(g["id"], uid)
                st.rerun()
            if leftover > 0 and not plan["done"] and st.button(
                    t("Move last month's unused budget ({x}) here", x=ui.money(leftover)), key=f"g_left_{g['id']}"):
                db.add_to_goal(g["id"], uid, leftover)
                st.rerun()

if _view == "history":
    rows = []
    cur = analytics.month_str(date.today())
    for i in range(5, -1, -1):
        m = analytics.add_months(cur, -i)
        for _, r in analytics.budget_vs_actual(uid, m).iterrows():
            rows.append({"month": m, "category": ui.cat_label(r["category_name"]), "type": t("Budget"), "RM": r["budget"]})
            rows.append({"month": m, "category": ui.cat_label(r["category_name"]), "type": t("Spent"), "RM": r["actual"]})
    if not rows:
        st.info(t("No budget history in the last 6 months."))
    else:
        df = pd.DataFrame(rows)
        fig = px.bar(df, x="category", y="RM", color="type", barmode="group", facet_col="month", facet_col_wrap=3)
        fig.update_xaxes(matches=None, showticklabels=True)
        st.plotly_chart(fig, width="stretch")
