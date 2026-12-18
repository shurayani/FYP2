"""Module 3: Transaction Management.

Laid out like a banking app: History is a read-only list grouped by day; clicking a transaction opens its details
printed as a receipt (with Split this bill, Edit and Delete). New expenses come from "Add expense" at the top or from
the Receipts page. Split bills, recurring bills and the price check have their own sections."""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src import db_manager as db
from utils import tx_detail, tx_tabs, ui
from utils.i18n import t

user = ui.require_login()
uid = user["id"]
cats = ui.category_map(uid)
labels = list(cats.keys())

actions = ui.page_header(t("Transactions"), t("Everything you spent, newest first. Click a transaction to see its receipt."))
from utils.config import IS_MOBILE
if not IS_MOBILE:                      # on the phone Scan is the round button and Add is on Home
  with actions:
    with st.container(horizontal=True, horizontal_alignment="right"):
        st.page_link("views/2_Receipts.py", label=t("Scan a receipt"), icon=":material/photo_camera:")
        if st.button(t("Add expense"), type="primary", icon=":material/add:", key="open_add"):
            ui.go_manual_entry()
if st.session_state.get("tx_flash"):                       # message from the last save / delete
    st.success(st.session_state.pop("tx_flash"))
ui.budget_banner(uid)

_view = ui.view_switcher("tx_view", {"history": t("History"), "split": t("Split bills"),
                                      "bills": t("Recurring bills"), "price": t("Price check")}, "history")

if _view == "history":
    all_rows = db.get_transactions(uid)
    f1, f2 = st.columns([4, 1], vertical_alignment="bottom")
    q = f1.text_input(t("Search"), placeholder=t("Search by shop name"), label_visibility="collapsed", key="tx_q")
    with f2.popover(t("Filters"), icon=":material/tune:", width="stretch"):
        default_start = date.today() - timedelta(days=365)
        rng = st.date_input(t("Date range"), value=(default_start, date.today()), key="tx_rng")
        cat_sel = st.selectbox(t("Category"), [t("All")] + labels, key="tx_cat")
        method = st.selectbox(t("Entry method"), [t("All"), t("Manual"), t("Receipt")], key="tx_src")
        only = st.selectbox(t("Show"), [t("All"), t("Unusual only"), t("Split only")], key="tx_only")
    start, end = (rng if isinstance(rng, (tuple, list)) and len(rng) == 2 else (default_start, date.today()))
    rows = [r for r in all_rows
            if str(start) <= r["date"] <= str(end)
            and (cat_sel == t("All") or r["category_id"] == cats.get(cat_sel))
            and (method == t("All") or r["is_manual"] == (1 if method == t("Manual") else 0))
            and (only == t("All") or (only == t("Unusual only") and r["is_anomaly"])
                 or (only == t("Split only") and float(r["others_share"] or 0) > 0))
            and (not q.strip() or q.strip().lower() in r["merchant"].lower())]

    if not all_rows:
        st.markdown(ui.empty(t("No transactions yet."), t("Scan a receipt or add an expense to get started.")),
                    unsafe_allow_html=True)
    elif not rows:
        st.markdown(ui.empty(t("Nothing matches."), t("Try another shop name or clear the filters.")), unsafe_allow_html=True)
    else:
        total = sum(float(r["amount"]) for r in rows)
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.caption(f"{len(rows)} {t('transaction(s)')} · {t('Total')}: {ui.money(total)}")
        export = pd.DataFrame({
            t("Date"): [r["date"] for r in rows], t("Merchant"): [r["merchant"] for r in rows],
            t("Category"): [ui.cat_label(r["category_name"]) for r in rows], "RM": [round(r["amount"], 2) for r in rows],
            t("Your share"): [round(max(r["amount"] - (r["others_share"] or 0), 0), 2) for r in rows],
            t("Source"): [t("Manual") if r["is_manual"] else t("Receipt") for r in rows]})
        c2.download_button(t("Export CSV"), export.to_csv(index=False).encode("utf-8"), width="stretch",
                           file_name=f"ipecs_transactions_{date.today()}.csv", mime="text/csv", icon=":material/download:")
        limit = st.session_state.setdefault("tx_limit", 40)
        by_day = {}
        for r in rows[:limit]:
            by_day.setdefault(r["date"], []).append(r)
        for day, day_rows in by_day.items():
            st.markdown(f"<div class='tx-day'><span>{tx_detail.day_label(date.fromisoformat(day))}</span>"
                        f"<span>{ui.money(sum(float(x['amount']) for x in day_rows))}</span></div>", unsafe_allow_html=True)
            for r in day_rows:
                tx_detail.tx_row(uid, r, "h")
        if len(rows) > limit:
            if st.button(t("Show more ({n} more)", n=len(rows) - limit), width="stretch", key="tx_more"):
                st.session_state["tx_limit"] = limit + 40
                st.rerun()

if _view == "split":
    tx_tabs.render_splits(uid)

if _view == "bills":
    tx_tabs.render_recurring(uid)

if _view == "price":
    tx_tabs.render_price_check(uid)
