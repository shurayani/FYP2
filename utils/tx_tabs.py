"""Extra tabs on the Transactions page: split bills, recurring bills and price check.
They belong to transaction management:
recurring bills create transactions, and price check reads the items stored with transactions."""
import difflib
import inspect
import re
from datetime import date

import pandas as pd
import streamlit as st

from src import analytics, db_manager as db, recurring
from src.split_math import allocate_by_item
from utils import ui
from utils.i18n import t

_e = ui._esc


def _bill_form(uid, b=None):
    """Add or edit a recurring bill (inside a dialog)."""
    cats = ui.category_map(uid)
    labels = list(cats.keys())
    id_to_label = {v: k for k, v in cats.items()}
    k = b["id"] if b else f"new_{st.session_state.setdefault('bill_n', 0)}"
    name = st.text_input(t("Name"), value=b["name"] if b else "", placeholder="Netflix", key=f"bf_n_{k}")
    amt = ui.money_input(t("Amount (RM)"), value=float(b["amount"]) if b else 0.0, key=f"bf_a_{k}")
    c1, c2 = st.columns(2)
    cur = id_to_label.get(b["category_id"], labels[0]) if b else labels[0]
    cat = c1.selectbox(t("Category"), labels, index=labels.index(cur), key=f"bf_c_{k}")
    day = c2.number_input(t("Day of the month"), min_value=1, max_value=31,
                          value=int(b["day_of_month"]) if b else date.today().day, step=1, key=f"bf_d_{k}")
    b1, b2 = st.columns(2)
    if b1.button(t("Save bill"), type="primary", width="stretch", key=f"bf_ok_{k}"):
        if not name.strip() or amt <= 0:
            st.error(t("A name and a positive amount are required."))
            return
        if b:
            db.update_bill(b["id"], uid, name=name.strip(), amount=amt, category_id=cats[cat], day_of_month=int(day))
        else:
            db.add_bill(uid, name, amt, cats[cat], int(day))
            st.session_state["bill_n"] = st.session_state.get("bill_n", 0) + 1
        st.session_state["tx_flash"] = t("Bill saved.")
        st.rerun()
    if b and b2.button(t("Delete bill"), width="stretch", key=f"bf_del_{k}"):
        db.delete_bill(b["id"], uid)
        st.session_state["tx_flash"] = t("Bill deleted.")
        st.rerun()


def _bill_details(uid, b):
    """One bill: what it is, and month by month whether it was paid (to check e.g. that rent was paid in October)."""
    hist = recurring.payment_history(uid, b, 12)
    expected = [h for h in hist if h["status"] in ("paid", "missing")]
    paid = [h for h in hist if h["status"] == "paid"]
    st.markdown(ui.row_html(ui.badge(b["category_name"]), b["name"],
                            f"{ui.cat_label(b['category_name'])} · {t('every month on day {d}', d=b['day_of_month'])}",
                            ui.money(b["amount"]), "", ui.pill(t("Active"), "green") if b["status"] == "active" else ui.pill(t("Paused"), "grey"),
                            flat=True), unsafe_allow_html=True)
    st.markdown(ui.kpis([(t("Months paid"), f"{len(paid)} / {len(expected)}" if expected else str(len(paid)),
                          ui._esc(t("since the bill was added")), "brand"),
                         (t("Paid in the last 12 months"), ui.money(sum(h["amount"] for h in paid)), "", "")]),
                unsafe_allow_html=True)
    st.markdown(ui.sec(t("Payment history")), unsafe_allow_html=True)
    labels = {"paid": ("green", None), "missing": ("red", t("Not recorded")), "skipped": ("grey", t("Skipped")),
              "before": ("grey", t("Before the bill was added")), "upcoming": ("amber", t("Not due yet"))}
    for h in hist:
        tone, text = labels[h["status"]]
        if h["status"] == "paid":
            text = t("Paid {x} on {d}", x=ui.money(h["amount"]), d=_day(h["date"]))
        c1, c2 = st.columns([4, 1.3], vertical_alignment="center")
        c1.markdown(f"<div class='sp-person'><b>{ui._esc(ui.month_label(h['month']))}</b>{ui.pill(text, tone)}</div>",
                    unsafe_allow_html=True)
        if h["status"] in ("missing", "before") and c2.button(t("Add payment"), key=f"bh_add_{b['id']}_{h['month']}",
                                                               width="stretch", help=t("Paid but forgot to record it? This adds the payment on the bill's day of that month.")):
            recurring.record_month(b, uid, h["month"])
            analytics.detect_anomalies(uid)
            st.rerun(scope="fragment")
    st.caption(t("A month counts as paid when a transaction that month has the bill's name or a similar one (for example 'sewa' and 'sewa rumah')."))


def render_recurring(uid):
    """Recurring bills: reminders (Add / Change amount / Skip), the list (pause / resume / edit), suggestions."""
    bills = db.get_bills(uid)
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    c1.caption(t("Get a reminder for bills you pay every month, like Netflix, a phone plan or rent. Nothing is added automatically: each month you add, change or skip the payment, and you can pause a bill at any time."))
    if c2.button(t("Add a recurring bill"), type="primary", icon=":material/add:", width="stretch", key="bill_new"):
        st.dialog(t("Add a recurring bill"))(_bill_form)(uid)

    ui.bill_reminders(uid, "rb")

    if bills:
        monthly = sum(float(b["amount"]) for b in bills if b["status"] == "active")
        st.markdown(ui.kpis([(t("Active bills"), sum(1 for b in bills if b["status"] == "active"), "", ""),
                             (t("Every month"), ui.money(monthly), "", "")]), unsafe_allow_html=True)
        st.markdown(ui.sec(t("Your recurring bills")), unsafe_allow_html=True)
    else:
        st.markdown(ui.empty(t("No recurring bills yet."), t("Add the bills you pay every month to get a reminder.")),
                    unsafe_allow_html=True)
    for b in bills:
        state = ui.pill(t("Active"), "green") if b["status"] == "active" else ui.pill(t("Paused"), "grey")
        with st.container(key=f"card_li_bill_{b['id']}"):
          r1, r2 = st.columns([4, 1.3], vertical_alignment="center")
          with r1:
              if ui.clickable_row(f"bill_{b['id']}", ui.row_html(ui.badge(b["category_name"]), b["name"],
                                  f"{ui.cat_label(b['category_name'])} · {t('every month on day {d}', d=b['day_of_month'])}",
                                  ui.money(b["amount"]), t("see payments"), state)):
                  st.dialog(b["name"], width="large")(_bill_details)(uid, b)
          with r2:
            with st.container(horizontal=True, horizontal_alignment="right"):
                if b["status"] == "active":
                    if st.button(t("Pause"), key=f"pause_{b['id']}"):
                        db.update_bill(b["id"], uid, status="paused")
                        st.rerun()
                elif st.button(t("Resume"), key=f"resume_{b['id']}"):
                    db.update_bill(b["id"], uid, status="active")
                    st.rerun()
                if st.button(t("Edit"), key=f"bedit_{b['id']}"):
                    st.dialog(t("Edit bill"))(_bill_form)(uid, b)

    sug = recurring.suggestions(uid)
    if sug:
        st.markdown(ui.sec(t("Found in your history")), unsafe_allow_html=True)
        st.caption(t("You paid these with a similar amount in at least 3 of the last 4 months."))
        for i, s in enumerate(sug):
            with st.container(key=f"card_li_sug_{i}"):
                c1, c2 = st.columns([4, 1.3], vertical_alignment="center")
                c1.markdown(ui.row_html(ui.badge(s["category_name"]), s["name"],
                                        f"{ui.cat_label(s['category_name'])} · {t('every month on day {d}', d=s['day_of_month'])}",
                                        ui.money(s["amount"])), unsafe_allow_html=True)
                if c2.button(t("Add as recurring"), key=f"sug_{i}", width="stretch", icon=":material/add:"):
                    db.add_bill(uid, s["name"], s["amount"], s["category_id"], s["day_of_month"])
                    st.rerun()


def render_price_check(uid):
    """Price check: compare what was paid for an item at each shop (from receipt items)."""
    st.caption(t("Search for something you have bought before to see what you paid at each shop and where it was cheapest."))

    items = db.get_item_history(uid)
    if not items:
        st.info(t("No receipt items saved yet. Scan receipts that list their items, then come back here."))
        return

    query = st.text_input(t("Item"), placeholder="Milo", key="pc_query")
    if not query.strip():
        common = pd.Series([i["item_name"].strip().upper() for i in items]).value_counts().head(8)
        if len(common):
            st.caption(t("Bought most often: {items}", items=", ".join(n.title() for n in common.index)))
        return

    tokens = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 1] or [query.lower().strip()]


    def _matches(name: str) -> bool:
        words = re.findall(r"[a-z0-9]+", name.lower())
        return all(any(tok in w or difflib.SequenceMatcher(None, tok, w).ratio() >= 0.8 for w in words) for tok in tokens)


    found = [i for i in items if _matches(i["item_name"])]
    if not found:
        st.info(t("Nothing on your receipts matches '{q}'. Try a shorter word, like the brand name.", q=query))
        return

    df = pd.DataFrame(found)
    df["amount"] = df["amount"].astype(float).round(2)
    df["product"] = df["item_name"].str.strip().str.upper()
    products = sorted(df["product"].unique())
    if len(products) > 1:                              # e.g. 'MILO 1KG' and 'MILO 3IN1 18S' are different products
        chosen = st.multiselect(t("Products found"), products, default=products, key="pc_products",
                                help=t("Remove products that are not the same item (another size or pack) to compare like with like."))
        df = df[df["product"].isin(chosen)]
        if df.empty:
            st.info(t("Choose at least one product."))
            return
    cheapest = df.loc[df["amount"].idxmin()]
    dearest = df.loc[df["amount"].idxmax()]

    st.markdown(ui.kpis([(t("Cheapest"), ui.money(cheapest["amount"]), _e(f"{cheapest['merchant']} · {cheapest['date']}"), "brand"),
                         (t("Most expensive"), ui.money(dearest["amount"]), _e(f"{dearest['merchant']} · {dearest['date']}"), ""),
                         (t("Times bought"), len(df), "", "")]), unsafe_allow_html=True)

    st.markdown(ui.sec(t("Lowest price at each shop")), unsafe_allow_html=True)
    per_shop = (df.sort_values("date", ascending=False)
                  .groupby("merchant", as_index=False)
                  .agg(low=("amount", "min"), last=("date", "first"), n=("amount", "size"))
                  .sort_values("low"))
    for i, (_, p_) in enumerate(per_shop.iterrows()):
        st.markdown(ui.row_html(ui.badge("x", letter=str(i + 1)) if i else ui.badge("Groceries", letter="1"),
                                p_["merchant"], t("Last bought {d} · {n} time(s)", d=p_["last"], n=int(p_["n"])),
                                ui.money(p_["low"]), "", ui.pill(t("Cheapest"), "green") if i == 0 else "", flat=True),
                    unsafe_allow_html=True)

    with st.expander(t("Every purchase ({n})", n=len(df))):
        st.dataframe(pd.DataFrame({t("Item as printed"): df["item_name"], t("Shop"): df["merchant"],
                                   t("Date"): df["date"], "RM": df["amount"]}), width="stretch", hide_index=True)
    st.caption(t("Prices are the line totals printed on the receipt. If you bought more than one, the price covers all of them, and different sizes are listed separately by name."))


# ---------------------------------------------------------------------------------------------- split bills
def _even_parts(total, n):
    """RM total over n people in whole sen; the first person (you) takes the leftover sen.
    _even_parts(100, 3) -> [33.34, 33.33, 33.33]."""
    cents = int(round(total * 100))
    base, rest = divmod(cents, n)
    return [(base + (1 if i < rest else 0)) / 100 for i in range(n)]


def _accepts_new_options() -> bool:
    """st.multiselect lets the user type a new name since Streamlit 1.45."""
    try:
        return "accept_new_options" in inspect.signature(st.multiselect).parameters
    except (TypeError, ValueError):
        return False


def _day(iso) -> str:
    try:
        return ui.local_date(date.fromisoformat(str(iso)[:10]))
    except ValueError:
        return str(iso)


def open_split_for(tx_id):
    """From a transaction: jump to the Split bills section."""
    st.session_state["_view_tx_view"] = "split"
    st.session_state[f"tx_view_{st.session_state.get('lang', 'en')}"] = "split"
    st.session_state["split_focus"] = tx_id
    st.rerun()


def status_pill(s_) -> str:
    """Green = paid back, amber = part paid, grey = still owes (colours like Splitwise / banking apps)."""
    if s_["remaining"] <= 0:
        return f"<span class='pill green'>{t('Paid back')}</span>"
    if s_["paid"] > 0:
        return f"<span class='pill amber'>{t('Paid {p}, {left} left', p=ui.money(s_['paid']), left=ui.money(s_['remaining']))}</span>"
    return f"<span class='pill grey'>{t('Owes {x}', x=ui.money(s_['remaining']))}</span>"


def add_people_form(uid, r, key):
    """Add people to one bill: names, then equal or typed amounts. r = transaction row (amount, id)."""
    paid = float(r["amount"])
    mine = round(paid - db.split_total(r["id"]), 2)
    if mine <= 0.005:
        st.caption(t("Other people owe the whole amount, so nothing more can be split."))
        return
    n = st.session_state.setdefault(f"split_n_{key}", 0)                 # new keys after a save = empty fields
    ms_args = {"accept_new_options": True} if _accepts_new_options() else {}
    names = st.multiselect(t("Who shared it? Type a name and press Enter."), db.split_people(uid),
                           key=f"sp_names_{key}_{n}", placeholder=t("e.g. Aina"), **ms_args)
    if not ms_args:                                                     # older Streamlit: names typed in a box
        typed = st.text_input(t("New names (comma separated)"), key=f"sp_typed_{key}_{n}")
        names = names + [x.strip() for x in typed.split(",") if x.strip()]
    names = list(dict.fromkeys(" ".join(x.split()) for x in names if x.strip()))
    if not names:
        st.caption(t("Your budgets, reports, Z-scores and forecasts will then count only your share."))
        return
    modes = ["even", "items", "custom"] if mine >= paid - 0.005 else ["even", "custom"]
    if "items" in modes and db.get_items(uid, transaction_id=r["id"]):    # a scanned receipt: split by item first
        modes = ["items", "even", "custom"]
    how = st.radio(t("How to split"), modes, horizontal=True, key=f"sp_how_{key}_{n}",
                   format_func=lambda k: {"even": t("Equally, me included"), "items": t("By item"),
                                          "custom": t("I type each amount")}[k])
    if how == "items":
        amounts = _by_item(uid, r, names, paid, f"{key}_{n}")
        if amounts is None:
            return
    elif how == "even":
        parts = _even_parts(mine, len(names) + 1)
        amounts = dict(zip(names, parts[1:]))
        st.caption(t("{n} people incl. you: {each} each. Your share becomes {m}.", n=len(names) + 1,
                     each=ui.money(parts[1]), m=ui.money(parts[0])))
    else:
        amounts = {}
        cols = st.columns(min(len(names), 3))
        for i, nm in enumerate(names):
            with cols[i % len(cols)]:
                amounts[nm] = ui.money_input(f"{nm} (RM)", value=0.0, key=f"sp_amt_{key}_{n}_{i}")
        st.caption(t("Your share becomes {m}.", m=ui.money(max(round(mine - sum(amounts.values()), 2), 0.0))))
    if st.button(t("Save split"), key=f"sp_save_{key}_{n}", type="primary"):
        total_new = round(sum(amounts.values()), 2)
        if any(v <= 0 for v in amounts.values()):
            st.error(t("Every person needs an amount above RM 0.00."))
        elif total_new > mine + 0.005:
            st.error(t("Others cannot owe more than your current share ({m}).", m=ui.money(mine)))
        else:
            for nm, v in amounts.items():
                db.add_split(uid, r["id"], nm, v)
            analytics.detect_anomalies(uid)                     # Z-scores use your share from now on
            st.session_state[f"split_n_{key}"] = n + 1
            st.session_state.pop("split_pick", None)
            st.session_state["tx_flash"] = t("Split saved. Your share of this bill is {m}.",
                                                m=ui.money(round(mine - total_new, 2)))
            st.rerun()


def _by_item(uid, r, names, paid, key):
    """Item table with a tick box per person; tax / charges / discount are shared in proportion."""
    me = t("Me")
    people = [me] + names
    items = db.get_items(uid, transaction_id=r["id"])
    rows = ([(i["item_name"], float(i["amount"])) for i in items] if items else [(t("Whole bill"), paid)])
    cols = {f"p{i}": p for i, p in enumerate(people)}
    base = pd.DataFrame({"item": [x for x, _ in rows], "amount": [a for _, a in rows], **{c: True for c in cols}})
    st.caption(t("Tick who had each item. A shared item (like a combo for everyone) is divided between the people ticked. "
                 "Add a row for anything missing, or change a price to break a combo into parts."))
    edited = st.data_editor(base, num_rows="dynamic", hide_index=True, width="stretch", key=f"sp_items_{key}",
                            column_config={"item": st.column_config.TextColumn(t("Item"), required=True),
                                           "amount": st.column_config.NumberColumn("RM", min_value=0.0, step=0.1, format="%.2f"),
                                           **{c: st.column_config.CheckboxColumn(p, default=True) for c, p in cols.items()}})
    lines = []
    for _, row in edited.iterrows():
        try:
            amt = float(row["amount"])
        except (TypeError, ValueError):
            continue
        if amt > 0:
            lines.append((amt, [p for c, p in cols.items() if bool(row.get(c))]))
    if not lines:
        st.warning(t("Add at least one item."))
        return None
    totals, subs = allocate_by_item(lines, people, paid)
    items_sum = round(sum(a for a, _ in lines), 2)
    diff = round(paid - items_sum, 2)
    st.dataframe(pd.DataFrame({
        t("Person"): people, t("Items"): [ui.money(subs[p]) for p in people],
        (t("Tax / charges") if diff >= 0 else t("Discount")): [ui.money(totals[p] - subs[p]) for p in people],
        t("Pays"): [ui.money(totals[p]) for p in people]}), width="stretch", hide_index=True)
    if abs(diff) > 0.005:
        st.caption(t("The items add up to {s}; the bill is {p}. The difference of {d} (tax, service charge or discount) is shared in proportion to what each person had.",
                     s=ui.money(items_sum), p=ui.money(paid), d=ui.money(abs(diff))))
    st.caption(t("Your share becomes {m}.", m=ui.money(totals[me])))
    return {p: totals[p] for p in names}


def _payment_form(uid, label, default_amount, key, on_save):
    """Popover: amount (part payments allowed), date and a note. on_save(amount, date, note)."""
    key = f"{key}_{int(round(default_amount * 100))}"                  # what is owed changed -> fresh fields
    with st.popover(label):
        amt = ui.money_input(t("Amount paid back (RM)"), value=default_amount, key=f"pay_amt_{key}")
        d = st.date_input(t("Paid on"), value=date.today(), key=f"pay_d_{key}")
        note = st.text_input(t("Note (optional)"), key=f"pay_note_{key}", placeholder=t("e.g. bank transfer"))
        if st.button(t("Save payment"), key=f"pay_ok_{key}", type="primary"):
            if amt <= 0:
                st.error(t("Enter an amount above RM 0.00."))
            elif amt > default_amount + 0.005:
                st.error(t("That is more than what is still owed ({x}).", x=ui.money(default_amount)))
            else:
                on_save(amt, d, note)
                st.session_state["tx_flash"] = t("Payment of {x} saved.", x=ui.money(amt))
                st.rerun()


def _person_actions(uid, s_):
    """Change who shared a bill: edit the name or amount, or remove the person (payments are recorded per person)."""
    with st.popover(t("Edit"), width="stretch"):
        e_name = st.text_input(t("Name"), value=s_["person_name"], key=f"sp_ename_{s_['id']}")
        e_amt = ui.money_input(t("Amount owed (RM)"), value=float(s_["amount"]), key=f"sp_eamt_{s_['id']}")
        if st.button(t("Save changes"), key=f"sp_esave_{s_['id']}", type="primary", width="stretch"):
            room = round(float(s_["bill_amount"]) - db.split_total(s_["transaction_id"]) + float(s_["amount"]), 2)
            if not e_name.strip() or e_amt <= 0:
                st.error(t("A name and a positive amount are required."))
            elif e_amt > room + 0.005:
                st.error(t("Others cannot owe more than the bill ({x}).", x=ui.money(s_["bill_amount"])))
            elif e_amt + 0.005 < s_["paid"]:
                st.error(t("{name} already paid back {x}. Remove a payment first.", name=s_["person_name"],
                           x=ui.money(s_["paid"])))
            else:
                db.update_split(s_["id"], uid, person_name=e_name, amount=e_amt)
                analytics.detect_anomalies(uid)
                st.rerun()
        if st.button(t("Remove from this bill"), key=f"sp_del_{s_['id']}", width="stretch"):
            db.delete_split(s_["id"], uid)
            analytics.detect_anomalies(uid)
            st.rerun()


def _bill_card(uid, tx, splits, focus=False):
    """One split bill: who owes what, with the actions next to each person."""
    others = round(sum(float(x["amount"]) for x in splits), 2)
    mine = round(float(tx["amount"]) - others, 2)
    with st.container(key=f"bill_{tx['id']}"):
        st.markdown(f"<div class='tx-row' style='border:0;padding:0;background:transparent'>"
                    f"<span class='tx-badge' style='background:{ui.cat_colour(tx['category_name'])}'>"
                    f"{ui._esc(ui.cat_label(tx['category_name'])[:1].upper())}</span><div class='tx-main'>"
                    f"<div class='tx-m'>{ui._esc(tx['merchant'])}</div><div class='tx-sub'>{_day(tx['date'])} · "
                    f"{t('you paid')} {ui.money(tx['amount'])}</div></div><div class='tx-amt'>{ui.money(mine)}"
                    f"<small>{t('your share')}</small></div></div>", unsafe_allow_html=True)
        for s_ in splits:
            p1, p2 = st.columns([4, 1], vertical_alignment="center")
            p1.markdown(f"<div class='sp-person'><span><b>{ui._esc(s_['person_name'])}</b> · {ui.money(s_['amount'])}</span>"
                        f"{status_pill(s_)}</div>", unsafe_allow_html=True)
            with p2:
                _person_actions(uid, s_)
        if mine > 0.005:
            with st.expander(t("Add people to this bill"), expanded=focus and not splits):
                add_people_form(uid, tx, f"b_{tx['id']}")


def _split_dialog_body(uid):
    txs = db.get_transactions(uid)
    if not txs:
        st.info(t("No transactions yet. Upload a receipt or add a transaction manually to get started."))
        return
    by_id = {x["id"]: x for x in txs}
    tid = st.selectbox(t("Which bill did you pay for others?"), list(by_id.keys()), key="split_tx_pick",
                       format_func=lambda i: f"{by_id[i]['date']} · {by_id[i]['merchant']} · RM {by_id[i]['amount']:.2f}"
                       + (f" · {t('split')} RM {by_id[i]['others_share']:.2f}" if by_id[i]["others_share"] else ""))
    add_people_form(uid, by_id[tid], f"n_{tid}")


def render_splits(uid):
    """Split bills, laid out like Splitwise: the money first (who owes you, record a payment), then the bills
    (who shared what, change a split), then the payment history."""
    splits = db.get_splits(uid)
    payments = db.get_payments(uid)
    open_ = [s_ for s_ in splits if s_["remaining"] > 0]
    people = {}
    for s_ in open_:
        people.setdefault(s_["person_name"].lower(), {"name": s_["person_name"], "rows": []})["rows"].append(s_)
    owed = round(sum(s_["remaining"] for s_ in open_), 2)

    top_l, top_r = st.columns([3, 1], vertical_alignment="center")
    with top_l:
        note = (t("from {n} people · {x} paid back so far", n=len(people), x=ui.money(sum(s_["paid"] for s_ in splits)))
                if splits else t("Paid for friends too? Split the bill and IPECS keeps track of who owes you."))
        st.markdown(f"<div class='owe-card'><div class='lb-label'>{t('Friends owe you')}</div>"
                    f"<div class='amt'>{ui.money(owed)}</div><div class='note'>{ui._esc(note)}</div></div>",
                    unsafe_allow_html=True)
    if top_r.button(t("Split a bill"), type="primary", icon=":material/call_split:", width="stretch", key="split_new"):
        st.dialog(t("Split a bill"))(_split_dialog_body)(uid)
    st.write("")

    txs = {x["id"]: x for x in db.get_transactions(uid)}
    grouped = {}
    for s_ in splits:
        grouped.setdefault(s_["transaction_id"], []).append(s_)
    focus = st.session_state.pop("split_focus", None)
    if focus in txs and focus not in grouped:                          # came from a transaction not split yet
        grouped = {focus: [], **grouped}
    waiting = [tid for tid, rows in grouped.items() if not rows or any(x["remaining"] > 0 for x in rows)]
    done = [tid for tid in grouped if tid not in waiting]

    left, right = st.columns(2, gap="medium")
    # 1. PEOPLE (left box): the only place where money paid back is recorded
    with left:
        with st.container(key="card_split_people"):
            st.markdown(ui.sec(t("Who owes you")), unsafe_allow_html=True)
            st.caption(t("When someone pays you back, record it here. One payment can cover several bills (oldest first)."))
            if not people:
                st.markdown(ui.empty(t("No one owes you money.") if splits else t("No split bills yet."),
                                     t("Everyone has paid you back.") if splits else t("Press Split a bill, or open a transaction in History and split it there.")),
                            unsafe_allow_html=True)
            for key, p in sorted(people.items(), key=lambda kv: -sum(x["remaining"] for x in kv[1]["rows"])):
                left_amt = round(sum(x["remaining"] for x in p["rows"]), 2)
                safe = key.replace(" ", "_")
                with st.container(key=f"person_{safe}"):
                    bills = ", ".join(x["merchant"] for x in sorted(p["rows"], key=lambda x: x["date"]))
                    st.markdown(f"<div class='person'><div><div class='tx-m'>{ui._esc(p['name'])}</div>"
                                f"<div class='tx-sub'>{ui._esc(t('{n} bill(s)', n=len(p['rows'])))} · {ui._esc(bills)}</div></div>"
                                f"<div class='amt'>{ui.money(left_amt)}</div></div>", unsafe_allow_html=True)
                    c1, c2 = st.columns(2)
                    with c1:
                        _payment_form(uid, t("Record payment"), left_amt, f"p_{safe}",
                                      lambda a, d, n, nm=p["name"]: db.pay_person(uid, nm, a, d, n))
                    if c2.button(t("Paid in full"), key=f"settle_{safe}", width="stretch"):
                        db.settle_person(uid, p["name"])
                        st.session_state["tx_flash"] = t("Marked {name} as paid back.", name=p["name"])
                        st.rerun()
    # 2. BILLS (right box): who shared each bill; change the split here
    with right:
        with st.container(key="card_split_bills"):
            st.markdown(ui.sec(t("Shared bills")), unsafe_allow_html=True)
            st.caption(t("Who shared each bill and how much. Use Edit to change a person's amount or remove them."))
            if not waiting:
                st.markdown(ui.empty(t("Nothing waiting."), t("Bills that are fully paid back are listed below.") if done else ""),
                            unsafe_allow_html=True)
            for tid in waiting:
                if tid in txs:
                    _bill_card(uid, txs[tid], grouped[tid], focus=(tid == focus))
    if done:
        with st.expander(t("Fully paid back ({n})", n=len(done))):
            for tid in done:
                if tid in txs:
                    _bill_card(uid, txs[tid], grouped[tid])
    if payments:
        with st.expander(t("Payment history ({n})", n=len(payments))):
            st.dataframe(pd.DataFrame({
                t("Paid on"): [p["paid_on"] for p in payments],
                t("From"): [p["person_name"] for p in payments],
                "RM": [round(float(p["amount"]), 2) for p in payments],
                t("For bill"): [f"{p['merchant']} ({p['bill_date']})" for p in payments],
                t("Note"): [p["note"] or "" for p in payments],
            }), width="stretch", hide_index=True)
            c1, c2 = st.columns(2)
            c1.download_button(t("Export CSV"), pd.DataFrame(payments)[["paid_on", "person_name", "amount", "merchant",
                                                                        "bill_date", "note"]].to_csv(index=False).encode("utf-8"),
                               file_name=f"ipecs_split_payments_{date.today()}.csv", mime="text/csv", width="stretch")
            with c2.popover(t("Remove a payment entered by mistake"), width="stretch"):
                pid = st.selectbox(t("Payment"), [p["id"] for p in payments], key="pay_del_pick",
                                   format_func=lambda i: next(f"{p['paid_on']} · {p['person_name']} · RM {p['amount']:.2f} · {p['merchant']}"
                                                              for p in payments if p["id"] == i))
                if st.button(t("Remove payment"), key="pay_del_btn"):
                    db.delete_payment(pid, uid)
                    st.session_state["tx_flash"] = t("Payment removed.")
                    st.rerun()
