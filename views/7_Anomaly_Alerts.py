"""Module 7: Anomaly Alert Management - view, review, dismiss and clear Z-score alerts (|Z| > threshold)."""
import streamlit as st

from src import analytics, db_manager as db
from utils import settings, tx_detail, ui
from utils.config import MIN_SAMPLES_FOR_ZSCORE
from utils.i18n import t

user = ui.require_login()
uid = user["id"]

actions = ui.page_header(t("Anomaly alerts"), t("Spending that does not fit your usual pattern in its category."))
with actions:
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button(t("Check again"), icon=":material/refresh:", key="al_rescan"):
            res = analytics.detect_anomalies(uid)
            st.session_state["al_flash"] = t("Scan complete: {f} anomalous transaction(s), {n} new alert(s).",
                                             f=res["flagged"], n=res["new_alerts"])
            st.rerun()
if st.session_state.get("al_flash"):
    st.success(st.session_state.pop("al_flash"))

active = db.get_alerts(uid, "active")
resolved = db.get_alerts(uid, "resolved")
high = sum(1 for a in active if analytics.severity(a["z_score"]) == "High")
st.markdown(ui.kpis([(t("To review"), len(active), "", "brand" if active else ""), (t("High"), high, ui._esc(t("|Z| of 3 or more")), ""),
                     (t("Resolved"), len(resolved), "", "")]), unsafe_allow_html=True)

st.markdown(ui.sec(t("To review")), unsafe_allow_html=True)
if not active:
    st.markdown(ui.empty(t("All clear."), t("No spending looks unusual right now.")), unsafe_allow_html=True)
for a in active:
    sev = analytics.severity(a["z_score"])
    direction = t("above") if a["z_score"] > 0 else t("below")
    sub = (f"{ui.cat_label(a['category_name'])} · {a['date']} · "
           f"{abs(a['z_score']):.1f} {t('standard deviations')} {direction} {t('the category mean')}")
    with st.container(key=f"card_li_al_{a['id']}"):
      r1, r2 = st.columns([4, 1.6], vertical_alignment="center")
      r1.markdown(ui.row_html(ui.badge(a["category_name"]), a["merchant"], sub, ui.money(a["amount"]), f"Z = {a['z_score']:.2f}",
                              ui.pill(t(sev), "red" if sev == "High" else "amber")), unsafe_allow_html=True)
      with r2:
        with st.container(horizontal=True, horizontal_alignment="right"):
            if st.button(t("Looks right"), key=f"rv_{a['id']}", icon=":material/check:",
                         help=t("Mark as reviewed: the amount is correct.")):
                db.set_alert_status(a["id"], uid, "reviewed")
                st.rerun()
            if st.button(t("Dismiss"), key=f"ds_{a['id']}", icon=":material/close:"):
                db.set_alert_status(a["id"], uid, "dismissed")
                st.rerun()

if resolved:
    with st.expander(t("Resolved ({n})", n=len(resolved))):
        for a in resolved:
            st.markdown(ui.row_html(ui.badge(a["category_name"]), a["merchant"], f"{a['date']} · Z = {a['z_score']:.2f}",
                                    ui.money(a["amount"]), "", ui.pill(t(a["status"]), "grey"), flat=True),
                        unsafe_allow_html=True)
        if st.button(t("Clear resolved alerts"), key="al_clear"):
            db.clear_resolved_alerts(uid)
            st.rerun()
st.caption(t("How it works: each transaction is compared with the others in its category. It is flagged when |Z| > {z} (the category needs at least {n} transactions).",
             z=settings.z_threshold(), n=MIN_SAMPLES_FOR_ZSCORE))
