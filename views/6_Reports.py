"""Module 6: Spending Report Management - generate, view, regenerate, download (PDF) and delete monthly reports."""
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from src import analytics, db_manager as db
from utils import ui
from utils.i18n import t

user = ui.require_login()
uid = user["id"]

months = ui.month_options(12, 0)
saved = {r["report_month"]: r for r in db.get_reports(uid)}
default = st.session_state.get("rp_month") or (max(saved) if saved else months[0])
actions = ui.page_header(t("Reports"), t("A summary of each month: totals, categories, budgets and top shops."))
with actions:
    a1, a2 = st.columns([1.4, 1], vertical_alignment="bottom")
    month = a1.selectbox(t("Month"), months, index=months.index(default) if default in months else 0,
                         format_func=lambda m: ui.month_label(m) + ("  ✓" if m in saved else ""),
                         label_visibility="collapsed", key="rp_month")
    if a2.button(t("Update report") if month in saved else t("Create report"), type="primary", width="stretch", key="rp_go"):
        db.save_report(uid, month, analytics.build_report(uid, month))
        st.rerun()

if month not in saved:
    st.markdown(ui.empty(t("No report for {m} yet.", m=ui.month_label(month)),
                         t("Press Create report to make one. Months with a saved report have a ✓ in the list.")),
                unsafe_allow_html=True)
    st.stop()

r = saved[month]
data = json.loads(r["report_data"])
h1, h2 = st.columns([3, 2], vertical_alignment="center")
h1.markdown(f"<div class='ph-title' style='font-size:1.25rem'>{ui._esc(ui.month_label(month))}</div>"
            f"<div class='ph-sub' style='font-size:.85rem'>{ui._esc(t('generated {d}', d=ui.local_time(r['generated_at'])))}</div>",
            unsafe_allow_html=True)
with h2:
    with st.container(horizontal=True, horizontal_alignment="right"):
        try:
            from src import report_pdf
            pdf = report_pdf.build_pdf(data, user["username"], t, ui.cat_label, ui.month_label(month))
            st.download_button(t("Download PDF"), pdf, file_name=f"IPECS_report_{month}.pdf",
                               mime="application/pdf", key=f"pdf_{r['id']}", icon=":material/picture_as_pdf:")
        except ImportError:
            st.caption(t("PDF download needs the reportlab package: pip install reportlab"))
        if st.button(t("Delete"), key=f"rd_{r['id']}", icon=":material/delete:"):
            db.delete_report(r["id"], uid)
            st.rerun()

top_shop = data["top_merchants"][0]["merchant"].title() if data["top_merchants"] else "—"
st.markdown(ui.kpis([
    (t("Total spent"), ui.money(data["total"]), "", "brand"),
    (t("Average per day"), ui.money(data["avg_daily"]), "", ""),
    (t("Highest category"), ui.cat_label(data["top_category"]) if data["top_category"] else "—", "", ""),
    (t("Top shop"), top_shop, ui._esc(ui.money(data["top_merchants"][0]["total"])) if data["top_merchants"] else "", "")]),
    unsafe_allow_html=True)

c1, c2 = st.columns([1, 1], gap="medium")
with c1:
    with st.container(key="box_rp_cats"):
        st.markdown(ui.sec(t("By category")), unsafe_allow_html=True)
        if not data["categories"]:
            st.markdown(ui.empty(t("Nothing spent this month.")), unsafe_allow_html=True)
        for c in data["categories"]:
            bud = c.get("budget")
            has_bud = bud is not None and not pd.isna(bud) and bud
            sub = f"{int(c['count'])} {t('transaction(s)')} · {c['share']:.0f}%"
            over = has_bud and c["total"] > bud
            st.markdown(ui.row_html(ui.badge(c["category"]), ui.cat_label(c["category"]), sub, ui.money(c["total"]),
                                    f"{t('budget')} {ui.money(bud)}" if has_bud else "",
                                    ui.pill(t("Over budget"), "red") if over else "", flat=True), unsafe_allow_html=True)
with c2:
    with st.container(key="box_rp_daily"):
        st.markdown(ui.sec(t("Spending per day")), unsafe_allow_html=True)
        if data["daily"]:
            fig = px.bar(pd.DataFrame(data["daily"]), x="date", y="total", labels={"total": "", "date": ""},
                         color_discrete_sequence=[ui.CHART_COLORS[0]])
            fig.update_traces(hovertemplate="%{x}: RM %{y:,.2f}<extra></extra>")
            fig.update_layout(height=260, margin=dict(t=8, b=8))
            st.plotly_chart(fig, width="stretch", key=f"daily_{r['id']}", config={"displayModeBar": False})
        else:
            st.markdown(ui.empty(t("Nothing spent this month.")), unsafe_allow_html=True)

c3, c4 = st.columns([1, 1], gap="medium")
with c3:
    with st.container(key="box_rp_trend"):
        st.markdown(ui.sec(t("Last 6 months")), unsafe_allow_html=True)
        tm = pd.DataFrame(data["trend_months"])
        tm["label"] = tm["month"].map(lambda m_: ui.month_label(m_)[:3] + " " + m_[2:4])
        fig = px.bar(tm, x="label", y="total", labels={"total": "", "label": ""}, color_discrete_sequence=["#9DB8AE"])
        fig.update_traces(marker_color=["#0B6B4F" if m_ == month else "#9DB8AE" for m_ in tm["month"]],
                          hovertemplate="RM %{y:,.2f}<extra></extra>")
        fig.update_layout(height=230, margin=dict(t=8, b=8), bargap=0.45)
        st.plotly_chart(fig, width="stretch", key=f"trend_{r['id']}", config={"displayModeBar": False})
with c4:
    with st.container(key="box_rp_shops"):
        st.markdown(ui.sec(t("Top shops")), unsafe_allow_html=True)
        if not data["top_merchants"]:
            st.markdown(ui.empty(t("Nothing spent this month.")), unsafe_allow_html=True)
        for i, m_ in enumerate(data["top_merchants"][:5], 1):
            st.markdown(ui.row_html(f"<span class='tx-badge' style='background:var(--hover);color:inherit'>{i}</span>",
                                    m_["merchant"].title(), t("{n} visit(s)", n=m_["visits"]), ui.money(m_["total"]), flat=True),
                        unsafe_allow_html=True)

if data["trends"]:
    with st.container(key="box_rp_notes"):
        st.markdown(ui.sec(t("What stood out")), unsafe_allow_html=True)
        st.markdown("".join(f"<div class='lg-alert'>{ui._esc(x)}</div>" for x in data["trends"]), unsafe_allow_html=True)
