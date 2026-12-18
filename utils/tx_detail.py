"""One transaction, shown the way a banking app does it: tap a row -> details.

The details are printed as a receipt that IPECS generates from the saved record, so a transaction typed in by hand
looks the same as a scanned one. When a scanned photo exists it can be opened under the receipt. The same dialog
offers Split this bill, Edit and Delete, and is used on the Transactions page and on the Dashboard."""
from datetime import date

import streamlit as st

from src import analytics, classifier, db_manager as db, personal, receipt_manager
from utils import ui
from utils.i18n import t

_e = ui._esc


def receipt_html(r, items, splits, n_parts=1) -> str:
    """The saved transaction as a printed receipt: shop, date, items (or one line), total, split, footer."""
    paid = float(r["amount"])
    lines = []
    if items:
        for i in items:
            lines.append(f"<div class='slip-line'><span class='slip-item'>{_e(i['item_name'])}</span>"
                         f"<span class='slip-dots'></span><span class='slip-amt'>{i['amount']:,.2f}</span></div>"
                         f"<div class='slip-tag'>{_e(ui.cat_label(i['category_name']))}"
                         + (f" · {_e(i['note'])}" if i.get("note") else "") + "</div>")
        items_sum = round(sum(float(i["amount"]) for i in items), 2)
        diff = round(paid - items_sum, 2)
        if abs(diff) > 0.005:
            label = t("Discount / rounding") if diff < 0 else t("Charges / tax")
            lines.append(f"<div class='slip-line'><span class='slip-item'>{_e(label)}</span><span class='slip-dots'></span>"
                         f"<span class='slip-amt'>{diff:,.2f}</span></div>")
    else:
        lines.append(f"<div class='slip-line'><span class='slip-item'>{_e(ui.cat_label(r['category_name']))}</span>"
                     f"<span class='slip-dots'></span><span class='slip-amt'>{paid:,.2f}</span></div>")
    split = ""
    if splits:
        rows = "".join(f"<div class='slip-line'><span class='slip-item'>{_e(s_['person_name'])}"
                       f"{' ✓' if s_['remaining'] <= 0 else ''}</span><span class='slip-dots'></span>"
                       f"<span class='slip-amt'>{float(s_['amount']):,.2f}</span></div>" for s_ in splits)
        mine = round(paid - sum(float(s_["amount"]) for s_ in splits), 2)
        split = (f"<div class='slip-rule'></div><div class='slip-sub'>{_e(t('Shared with'))}</div>{rows}"
                 f"<div class='slip-line'><b class='slip-item'>{_e(t('Your share'))}</b><span class='slip-dots'></span>"
                 f"<b class='slip-amt'>{mine:,.2f}</b></div>")
    source = t("Receipt scan") if not r["is_manual"] else t("Manual entry")
    part = (f" · {t('part {n} of a receipt split by category', n=n_parts)}" if n_parts > 1 else "")
    ref = str(r["id"]).replace("-", "")[:8].upper()
    return ("<div class='slip-wrap'><div class='slip'>"
            f"<div class='slip-head'><span class='slip-brand'>IPECS</span><span class='slip-sub'>{_e(t('Ref'))} {ref}</span></div>"
            f"<div class='slip-shop'>{_e(r['merchant'])}</div>"
            f"<div class='slip-sub slip-c'>{_e(ui.local_date(date.fromisoformat(r['date'])))}</div>"
            f"<div class='slip-rule'></div>{''.join(lines)}<div class='slip-rule'></div>"
            f"<div class='slip-total'><span>{_e(t('TOTAL'))}</span><span>RM {paid:,.2f}</span></div>{split}"
            f"<div class='slip-foot'>{_e(source)}{_e(part)}</div></div></div>")


def _details(uid, tx_id):
    r = db.get_transaction(tx_id)
    if not r or r["is_deleted"]:
        st.info(t("This transaction no longer exists."))
        return
    cats = ui.category_map(uid)
    labels = list(cats.keys())
    id_to_label = {v: k for k, v in cats.items()}
    others = db.split_total(tx_id)
    splits = db.get_splits(uid, transaction_id=tx_id)
    items = db.get_items(uid, transaction_id=tx_id)
    paid = float(r["amount"])
    mine = round(paid - others, 2)
    n_parts = 1
    if r["receipt_id"]:
        n_parts = sum(1 for x in db.get_transactions(uid) if x["receipt_id"] == r["receipt_id"])

    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown(receipt_html(r, items, splits, n_parts), unsafe_allow_html=True)
        if r["receipt_id"]:
            rc = db.get_receipt(r["receipt_id"])
            img = receipt_manager.read_image_bytes(rc["file_path"]) if rc and not rc["is_deleted"] else None
            if img:
                with st.expander(t("Original photo")):
                    try:
                        st.image(img, width="stretch")
                    except Exception:
                        st.caption(t("Image file not found on this device."))

    with right:
        edit_key = f"tx_edit_{tx_id}"
        if st.session_state.get(edit_key):                              # ---------- edit
            st.markdown(ui.sec(t("Edit transaction")), unsafe_allow_html=True)
            m = st.text_input(t("Merchant"), value=r["merchant"], key=f"e_m_{tx_id}")
            d = st.date_input(t("Date"), value=date.fromisoformat(r["date"]), key=f"e_d_{tx_id}")
            a = ui.money_input(t("Amount (RM)"), value=paid, key=f"edit_a_{tx_id}")
            cur = id_to_label.get(r["category_id"], labels[0])
            c = st.selectbox(t("Category"), labels, index=labels.index(cur), key=f"e_c_{tx_id}")
            b1, b2 = st.columns(2)
            if b1.button(t("Save changes"), type="primary", width="stretch", key=f"e_ok_{tx_id}"):
                if not m.strip() or a <= 0:
                    st.error(t("Merchant and a positive amount are required."))
                elif a + 0.005 < others:
                    st.error(t("The amount cannot be less than what others owe on this bill ({x}). Change the split first.",
                               x=ui.money(others)))
                else:
                    db.update_transaction(tx_id, uid, merchant=m.strip(), date=d, amount=a, category_id=cats[c])
                    analytics.detect_anomalies(uid)
                    st.session_state.pop(edit_key, None)
                    st.session_state["tx_flash"] = t("Transaction updated.")
                    st.rerun()
            if b2.button(t("Cancel"), width="stretch", key=f"e_no_{tx_id}"):
                st.session_state.pop(edit_key, None)
                st.rerun(scope="fragment")
            return

        info = [(t("Category"), ui.cat_label(r["category_name"])),
                (t("Date"), ui.local_date(date.fromisoformat(r["date"]))),
                (t("Recorded"), ui.local_time(r["created_at"])),
                (t("Source"), t("Receipt scan") if not r["is_manual"] else t("Manual entry"))]
        if splits:
            info.append((t("Your share"), ui.money(mine)))
        if r["is_anomaly"]:
            info.append((t("Unusual for this category"), f"Z = {float(r['z_score'] or 0):.2f}"))
        st.markdown("<div class='tx-info'>" + "".join(f"<span>{_e(k)}</span><span>{_e(v)}</span>" for k, v in info)
                    + "</div>", unsafe_allow_html=True)

        st.markdown(ui.sec(t("Split with friends")), unsafe_allow_html=True)
        from utils import tx_tabs
        for s_ in splits:
            st.markdown(f"<div class='sp-person'><span><b>{_e(s_['person_name'])}</b> · {ui.money(s_['amount'])}</span>"
                        f"{tx_tabs.status_pill(s_)}</div>", unsafe_allow_html=True)
        if splits and st.button(t("Manage in Split bills"), key=f"go_split_{tx_id}", width="stretch"):
            tx_tabs.open_split_for(tx_id)
        if mine > 0.005:
            with st.expander(t("Add people to this bill") if splits else t("Split this bill")):
                tx_tabs.add_people_form(uid, {**r, "others_share": others}, f"d_{tx_id}")
        elif not splits:
            st.caption(t("Other people owe the whole amount, so nothing more can be split."))

        if items and not splits:
            with st.expander(t("Move an item to another category")):
                it_by_id = {i["id"]: i for i in items}
                others_c = [l_ for l_ in labels if cats[l_] != r["category_id"]]
                it_id = st.selectbox(t("Item"), list(it_by_id.keys()), key=f"mv_i_{tx_id}",
                                     format_func=lambda i: f"{it_by_id[i]['item_name']} · RM {it_by_id[i]['amount']:.2f}")
                new_cat = st.selectbox(t("Move to"), others_c, key=f"mv_c_{tx_id}")
                if st.button(t("Move item"), key=f"mv_ok_{tx_id}") and new_cat:
                    db.move_item(uid, it_id, cats[new_cat])
                    analytics.detect_anomalies(uid)
                    st.session_state["tx_flash"] = t("Moved {item} to {cat}.", item=it_by_id[it_id]["item_name"], cat=new_cat)
                    st.rerun()
        elif items:
            st.caption(t("This bill is split with other people, so its items cannot be moved. Remove the split first."))

        st.write("")
        b1, b2 = st.columns(2)
        if b1.button(t("Edit"), width="stretch", key=f"e_go_{tx_id}", icon=":material/edit:"):
            st.session_state[edit_key] = True
            st.rerun(scope="fragment")
        confirm = f"tx_del_{tx_id}"
        if st.session_state.get(confirm):
            if b2.button(t("Yes, delete it"), type="primary", width="stretch", key=f"del_yes_{tx_id}"):
                db.delete_transaction(tx_id, uid)
                analytics.detect_anomalies(uid)
                st.session_state.pop(confirm, None)
                st.session_state["tx_flash"] = t("Transaction deleted.")
                st.rerun()
            st.caption(t("Deleting also removes its items and any split with friends."))
        elif b2.button(t("Delete"), width="stretch", key=f"del_go_{tx_id}", icon=":material/delete:"):
            st.session_state[confirm] = True
            st.rerun(scope="fragment")


def open_details(uid, tx_id):
    st.dialog(t("Transaction details"), width="large")(_details)(uid, tx_id)


def _add(uid):
    cats = ui.category_map(uid)
    labels = list(cats.keys())
    id_to_label = {v: k for k, v in cats.items()}
    auto = t("Auto (classify automatically)")
    n = st.session_state.setdefault("add_tx_n", 0)                     # new keys after every save = empty fields
    m = st.text_input(t("Merchant"), key=f"add_m_{n}", placeholder=t("e.g. Mydin"))
    c1, c2 = st.columns(2)
    d = c1.date_input(t("Date"), value=date.today(), key=f"add_d_{n}")
    with c2:
        a = ui.money_input(t("Amount (RM)"), value=0.0, key=f"add_a_{n}")
    c = st.selectbox(t("Category"), [auto] + labels, key=f"add_c_{n}")
    ui.new_category_box(uid, "tx")
    if st.button(t("Save expense"), type="primary", width="stretch", key=f"add_ok_{n}"):
        if not m.strip() or a <= 0:
            st.error(t("Merchant and a positive amount are required."))
            return
        if c == auto:                                                   # the user's own earlier choice first
            mem = personal.merchant_memory(uid, m)
            cid = mem["id"] if mem else classifier.predict_category_id(m)
        else:
            cid = cats.get(c)
        if cid not in id_to_label:
            cid = list(cats.values())[0]
        if ui.budget_gate(uid, [(cid, a)], d, "tx_add"):               # over budget: first press only warns
            db.add_transaction(uid, m, d, a, cid, is_manual=True, predicted_category_id=cid if c == auto else None)
            analytics.detect_anomalies(uid)
            st.session_state["add_tx_n"] = n + 1
            st.session_state["tx_flash"] = t("Saved {m} · {a}.", m=m.strip(), a=ui.money(a))
            st.rerun()


def open_add(uid):
    st.dialog(t("Add expense"))(_add)(uid)


def day_label(d: date) -> str:
    from datetime import timedelta
    today = date.today()
    if d == today:
        return t("Today")
    if d == today - timedelta(days=1):
        return t("Yesterday")
    return ui.local_date(d)


def tx_row(uid, r, key_prefix="tx", flat=False, show_date=False):
    """One transaction as a row; clicking anywhere on it opens the details."""
    sub = [ui.cat_label(r["category_name"])]
    if show_date:
        sub.insert(0, day_label(date.fromisoformat(r["date"])))
    else:
        sub.append(t("Receipt") if not r["is_manual"] else t("Manual"))
    if r.get("item_count"):
        sub.append(f"{r['item_count']} {t('items')}")
    pills = ""
    if r["is_anomaly"]:
        pills += ui.pill(t("Unusual"), "red")
    share = ""
    if float(r.get("others_share") or 0) > 0:
        pills += ui.pill(t("Split"), "green")
        share = f"{t('yours')} {ui.money(max(float(r['amount']) - float(r['others_share']), 0))}"
    html = ui.row_html(ui.badge(r["category_name"]), r["merchant"], " · ".join(sub), ui.money(r["amount"]), share,
                       pills, flat=flat)
    with st.container(key=f"txrow_{key_prefix}_{r['id']}"):
        st.markdown(html, unsafe_allow_html=True)
        if st.button(t("Open"), key=f"txopen_{key_prefix}_{r['id']}"):
            open_details(uid, r["id"])
