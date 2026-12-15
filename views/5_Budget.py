"""Module 5: Budget Management - a monthly spending limit (budget) per category, with the spending pace, a safe
amount per day, a warning before saving a transaction that goes over budget, and the budget history."""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from src import analytics, db_manager as db
from utils import ui
from utils.i18n import t

user = ui.require_login()
uid = user["id"]
cats = ui.category_map(uid)


def _budget_form(month, b=None):
    """Set a budget for one category (new) or change / remove an existing one."""
    if b is None:
        cat = st.selectbox(t("Category"), list(cats.keys()), key="bf_cat")
    else:
        st.markdown(f"**{ui.cat_label(b['category_name'])}** · {ui.month_label(month)}")
    key = b["budget_id"] if b is not None else f"new_{st.session_state.setdefault('bud_n', 0)}"
    amt = ui.money_input(t("Monthly budget (RM)"), value=float(b["budget"]) if b is not None else 0.0, key=f"bf_amt_{key}")
    c1, c2 = st.columns(2)
    if c1.button(t("Save budget"), type="primary", width="stretch", key=f"bf_ok_{key}"):
        if amt <= 0:
            st.error(t("Budget must be greater than zero."))
            return
        if b is None:
            db.upsert_budget(uid, cats[cat], month, amt)
            st.session_state["bud_n"] = st.session_state.get("bud_n", 0) + 1
        else:
            db.update_budget(b["budget_id"], uid, amt)
        st.session_state["bud_flash"] = t("Budget saved.")
        st.rerun()
    if b is not None and c2.button(t("Remove budget"), width="stretch", key=f"bf_del_{key}"):
        db.delete_budget(b["budget_id"], uid)
        st.session_state["bud_flash"] = t("Budget removed.")
        st.rerun()


months = ui.month_options(12, 1)
actions = ui.page_header(t("Budgets"), t("Set a monthly limit per category. IPECS tells you how much is safe to spend each day."))
with actions:
    a1, a2 = st.columns([1.3, 1], vertical_alignment="bottom")
    month = a1.selectbox(t("Month"), months, index=months.index(analytics.month_str(date.today())),
                         format_func=ui.month_label, label_visibility="collapsed", key="bud_month")
    if a2.button(t("Set a budget"), type="primary", icon=":material/add:", key="bud_new", width="stretch"):
        st.dialog(t("Set a budget"))(_budget_form)(month)
if st.session_state.get("bud_flash"):
    st.success(st.session_state.pop("bud_flash"))

_view = ui.view_switcher("bg_view", {"current": t("This month"), "history": t("Last 6 months")}, "current")

if _view == "current":
    bva = analytics.budget_pace(uid, month)
    if bva.empty:
        st.markdown(ui.empty(t("No budgets for {m} yet.", m=ui.month_label(month)),
                             t("Press Set a budget to add a monthly limit for a category.")), unsafe_allow_html=True)
    else:
        tb, ta = float(bva["budget"].sum()), float(bva["actual"].sum())
        pct = ta / tb * 100 if tb else 0
        tiles = [(t("Total budget"), ui.money(tb), "", "brand"), (t("Spent"), ui.money(ta), f"{pct:.0f}%", ""),
                 (t("Left"), ui.money(max(tb - ta, 0)), "", "")]
        if bva["days_left"].notna().any():
            tiles.append((t("Safe per day"), ui.money(float(bva["safe_per_day"].fillna(0).sum())),
                          ui._esc(t("for {n} more day(s)", n=int(bva["days_left"].dropna().iloc[0]))), ""))
        st.markdown(ui.kpis(tiles), unsafe_allow_html=True)
        st.markdown(ui.sec(t("By category")), unsafe_allow_html=True)
        for _, b in bva.sort_values("pct", ascending=False).iterrows():
            col = ui.tone_colour(b["pct"])
            note = ""
            if b["days_left"] is not None and not pd.isna(b["days_left"]):        # current month: spending pace
                if b["over_on"] == "now":
                    note = f"<div class='lg-warn'>{ui._esc(t('Over budget by {x}.', x=ui.money(b['actual'] - b['budget'])))}</div>"
                else:
                    note = f"<div class='tx-sub' style='margin-top:.4rem'>{ui._esc(t('Safe to spend {x} per day.', x=ui.money(b['safe_per_day'])))}"
                    if isinstance(b["over_on"], date):
                        note += " " + ui._esc(t("At this pace you pass the budget on {d}.", d=ui.local_date(b["over_on"])))
                    note += "</div>"
            with st.container(key=f"card_li_bud_{b['budget_id']}"):
              r1, r2 = st.columns([5, 1], vertical_alignment="center")
              r1.markdown(f"<div class='tx-row' style='display:block'><div style='display:flex;align-items:center;gap:.85rem'>"
                        f"{ui.badge(b['category_name'])}<div class='tx-main'><div class='tx-m'>{ui._esc(ui.cat_label(b['category_name']))}</div>"
                        f"<div class='tx-sub'>{ui.money(b['actual'])} {ui._esc(t('of'))} {ui.money(b['budget'])}</div></div>"
                        f"<div class='tx-amt'>{ui.money(b['remaining']) if b['remaining'] >= 0 else '−' + ui.money(-b['remaining'])}"
                        f"<small>{ui._esc(t('left') if b['remaining'] >= 0 else t('over'))}</small></div></div>"
                        f"<div class='bar'><i style='width:{min(100, b['pct']):.0f}%;background:{col}'></i></div>{note}</div>",
                        unsafe_allow_html=True)
              if r2.button(t("Edit"), key=f"bedit_{b['budget_id']}", width="stretch", icon=":material/edit:"):
                  st.dialog(t("Edit budget"))(_budget_form)(month, b)

if _view == "history":
    cur = analytics.month_str(date.today())
    rows = []
    for i in range(5, -1, -1):
        m = analytics.add_months(cur, -i)
        bva_m = analytics.budget_vs_actual(uid, m)
        if not bva_m.empty:
            rows.append({"month": ui.month_label(m)[:3] + " " + m[2:4], "budget": float(bva_m["budget"].sum()),
                         "spent": float(bva_m["actual"].sum())})
    if not rows:
        st.markdown(ui.empty(t("No budget history in the last 6 months.")), unsafe_allow_html=True)
    else:
        df = pd.DataFrame(rows)
        with st.container(key="box_bhist"):
            st.markdown(ui.sec(t("Budget and spending per month")), unsafe_allow_html=True)
            long = df.melt(id_vars="month", value_vars=["budget", "spent"], var_name="type", value_name="RM")
            long["type"] = long["type"].map({"budget": t("Budget"), "spent": t("Spent")})
            fig = px.bar(long, x="month", y="RM", color="type", barmode="group", labels={"month": "", "type": ""},
                         color_discrete_sequence=["#C9CED4", ui.CHART_COLORS[0]])
            fig.update_layout(height=300, legend=dict(orientation="h", y=1.12), margin=dict(t=10, b=10))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            st.dataframe(pd.DataFrame({t("Month"): df["month"], t("Budget"): df["budget"].map(ui.money),
                                       t("Spent"): df["spent"].map(ui.money),
                                       t("Difference"): (df["budget"] - df["spent"]).map(ui.money)}),
                         width="stretch", hide_index=True)
