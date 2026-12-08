"""Module 8: Spending Forecast Management - Prophet forecasts per category + optional Gemini insights."""
from datetime import date

import streamlit as st

from src import analytics, db_manager as db, forecast as fc
from utils import gemini_helper, ui
from utils.config import MIN_MONTHS_FOR_FORECAST
from utils.i18n import t

user = ui.require_login()
uid = user["id"]

actions = ui.page_header(t("Forecast"), t("What you are likely to spend next month in each category, worked out from your history."))
with actions:
    with st.container(horizontal=True, horizontal_alignment="right"):
        go = st.button(t("Recalculate"), type="primary", icon=":material/refresh:", key="fc_go")
if go:
    with st.spinner(t("Forecasting...")):
        try:
            res = fc.generate_forecasts(uid)
            st.session_state.pop("ai_insights", None)
            if res["saved"]:
                st.success(t("{n} forecast(s) saved for {m}.", n=res["saved"], m=ui.month_label(res["target"])))
            else:
                st.warning(t("Not enough history to forecast yet. Record transactions across at least {n} different months.", n=MIN_MONTHS_FOR_FORECAST))
            if res.get("from_bills"):
                st.caption(t("Your recurring bills are included as known costs: {b}.",
                             b=", ".join(f"{ui.cat_label(n)} {ui.money(a)}" for n, a in res["from_bills"])))
            if res["skipped"]:
                st.caption(t("Skipped (not enough history): ") + ", ".join(ui.cat_label(x) for x in res["skipped"]))
        except Exception as e:
            st.error(f"{t('Forecast failed')}: {e}")

saved = db.get_forecasts(uid)
months = sorted({f["forecast_month"] for f in saved}, reverse=True)
if not months:
    st.markdown(ui.empty(t("No forecast yet."), t("Press Recalculate. IPECS needs at least {n} complete months of spending per category.",
                                                  n=MIN_MONTHS_FOR_FORECAST)), unsafe_allow_html=True)
    st.stop()

month = months[0] if len(months) == 1 else st.selectbox(t("Forecast month"), months, format_func=ui.month_label,
                                                        label_visibility="collapsed")
rows = sorted(db.get_forecasts(uid, month), key=lambda r: -r["forecast_amount"])
cur_actual = analytics.monthly_summary(uid, analytics.month_str(date.today()))
cur_map = dict(zip(cur_actual["category_id"], cur_actual["total"])) if not cur_actual.empty else {}
total = sum(r["forecast_amount"] for r in rows)
lo = sum(r["confidence_lower"] or 0 for r in rows)
hi = sum(r["confidence_upper"] or 0 for r in rows)
st.markdown(ui.kpis([(t("Forecast for {m}", m=ui.month_label(month)), ui.money(total),
                      ui._esc(t("likely between {a} and {b}", a=ui.money(lo), b=ui.money(hi))), "brand"),
                     (t("This month so far"), ui.money(sum(cur_map.values())), "", ""),
                     (t("Categories"), len(rows), "", "")]), unsafe_allow_html=True)

st.markdown(ui.sec(t("By category")), unsafe_allow_html=True)
top = max((r["confidence_upper"] or r["forecast_amount"]) for r in rows) or 1
bill_map = {}
for b in db.get_bills(uid):
    if b["status"] == "active":
        bill_map[b["category_id"]] = bill_map.get(b["category_id"], 0.0) + float(b["amount"])
for r in rows:
    actual = float(cur_map.get(r["category_id"], 0.0))
    sub = f"{t('Range')} {ui.money(r['confidence_lower'])} – {ui.money(r['confidence_upper'])}"
    if r["category_id"] in bill_map:
        sub += f" · {t('includes recurring bills')} {ui.money(bill_map[r['category_id']])}"
    if actual > 0:
        sub += f" · {t('this month')} {ui.money(actual)}"
    lo_w = (r["confidence_lower"] or 0) / top * 100
    hi_w = (r["confidence_upper"] or 0) / top * 100
    mid = r["forecast_amount"] / top * 100
    f1, f2 = st.columns([14, 1], vertical_alignment="center")
    f1.markdown(f"<div class='tx-row flat' style='display:block'><div style='display:flex;align-items:center;gap:.85rem'>"
                f"{ui.badge(r['category_name'])}<div class='tx-main'><div class='tx-m'>{ui._esc(ui.cat_label(r['category_name']))}</div>"
                f"<div class='tx-sub'>{ui._esc(sub)}</div></div><div class='tx-amt'>{ui.money(r['forecast_amount'])}</div></div>"
                f"<div class='bar' style='position:relative'><i style='position:absolute;left:{lo_w:.1f}%;width:{max(hi_w - lo_w, 1):.1f}%;"
                f"background:color-mix(in srgb, {ui.cat_colour(r['category_name'])} 35%, transparent)'></i>"
                f"<i style='position:absolute;left:{max(mid - 0.6, 0):.1f}%;width:1.2%;background:{ui.cat_colour(r['category_name'])}'></i></div></div>",
                unsafe_allow_html=True)
    if f2.button("", key=f"fd_{r['id']}", icon=":material/delete:", help=t("Remove this forecast (Recalculate makes it again).")):
        db.delete_forecast(r["id"], uid)
        st.rerun()
st.caption(t("Worked out with Prophet from your last 12 months (at least {n} complete months per category; the current month is not counted). Active recurring bills are added as known costs. The shaded bar is the likely range.",
             n=MIN_MONTHS_FOR_FORECAST))

with st.container(key="box_ai"):
    st.markdown(ui.sec(t("Written insights")), unsafe_allow_html=True)
    if not gemini_helper.is_configured():
        st.caption(t("Optional: add GEMINI_API_KEY to .env to get written insights when online."))
    elif not ui.online_status():
        st.caption(t("Offline — showing the Prophet forecast only. AI insights appear when you are online."))
    else:
        if st.button(t("Explain my forecast"), key="fc_ai"):
            with st.spinner(t("Asking Gemini...")):
                language = "Bahasa Melayu" if st.session_state.get("lang") == "ms" else "English"
                st.session_state["ai_insights"] = fc.get_ai_insights(uid, month, language) or t("AI insights are unavailable right now.")
        if st.session_state.get("ai_insights"):
            st.write(st.session_state["ai_insights"])
