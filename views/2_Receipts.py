"""Module 2: Receipt Management - upload / camera, Gemini extraction, confirmation form, manual entry, gallery.
A scanned receipt with items is saved as one transaction per category of its items (each item keeps its own
category); without items it is saved as one transaction. Manual entry is always one transaction."""
import uuid
from datetime import date

import pandas as pd
import streamlit as st

from src import analytics, classifier, db_manager as db, ocr_module, personal, preprocessor, receipt_manager
from utils import ui
from utils.config import LOW_CONFIDENCE_THRESHOLD
from utils.i18n import t

user = ui.require_login()
uid = user["id"]
ui.page_header(t("Receipts"), t("Scan a receipt and IPECS reads the shop, date, total and every item. No receipt? Use manual entry."),
               ratio=None)
ui.budget_banner(uid)

cats = ui.category_map(uid)                       # {label: id}
labels = list(cats.keys())
id_to_label = {v: k for k, v in cats.items()}

_view = ui.view_switcher("rc_view", {"ocr": t("Scan receipt"), "manual": t("Manual entry"),
                                      "gallery": t("Saved receipts")}, "ocr")


def _category_index(cat_id):
    return labels.index(id_to_label[cat_id]) if cat_id in id_to_label else 0


def _spread(groups, diff):
    """Spread `diff` (RM, may be negative) over the category totals in proportion to their size, in whole sen."""
    total = sum(groups.values())
    cents = round(diff * 100)
    alloc = {k: round(cents * v / total) for k, v in groups.items()}
    alloc[max(groups, key=groups.get)] += cents - sum(alloc.values())
    return {k: round(groups[k] + alloc[k] / 100, 2) for k in groups}


def item_editor(key, items, total, default_label):
    """Item-level editor: one row per purchased item, each with its own category.
    Returns (item_rows, groups, ok): item_rows = [(name, amount, category_label, note)], groups = [(category_label, amount)]
    (items grouped by category; a small tax/rounding/discount difference is added to the biggest group)."""
    base = pd.DataFrame({
        "item": [i["name"] or "-" for i in items],
        "amount": [i["amount"] for i in items],
        "category": [ui.cat_label(i["category"]) if i["category"] and ui.cat_label(i["category"]) in cats else default_label
                     for i in items]})
    def _note(i):
        if i.get("remembered"):
            return t("Same as last time")
        if i.get("model_filled"):
            return t("Set by the model")
        if i.get("model_chosen") and i.get("gemini_category"):
            return t("Gemini suggested {c}", c=ui.cat_label(i["gemini_category"]))
        mc = i.get("model_category")
        if mc and i.get("category") and mc != i["category"]:
            return t("Model suggests {c}", c=ui.cat_label(mc))
        return ""
    base["hint"] = [_note(i) for i in items]          # what IPECS did (read-only)
    base["note"] = [t("Discount {d} (price {p})", d=ui.money(i["discount"]), p=ui.money(i["price"]))
                    if i.get("discount") else "" for i in items]   # the user's own note (editable)
    unknown = sum(1 for i in items if not (i["category"] and ui.cat_label(i["category"]) in cats))
    if unknown:
        st.warning(t("{n} item(s) could not be categorised because the name is unreadable or only a code. They use the shop's category - please check them.", n=unknown))
    edited = st.data_editor(
        base, num_rows="dynamic", hide_index=True, width="stretch", key=f"{key}_items",
        column_config={
            "item": st.column_config.TextColumn(t("Item"), required=True),
            "amount": st.column_config.NumberColumn(t("Amount (RM)"), min_value=0.01, step=0.10, format="%.2f", required=True),
            "category": st.column_config.SelectboxColumn(t("Category"), options=labels, required=True),
            "hint": st.column_config.TextColumn(t("IPECS"), disabled=True),
            "note": st.column_config.TextColumn(t("Your note"), max_chars=120,
                                                help=t("What the item really is, e.g. 'overnight pads' for a short "
                                                       "or unclear name. IPECS learns from it when the model is retrained.")),
        })
    st.caption(t("Tip: if an item name is short or unclear, write what it is in Your note. "
                 "IPECS remembers your category for that item next time."))
    item_rows = [(str(r["item"]).strip(), round(float(r["amount"]), 2), r["category"],
                  (str(r["note"]).strip() if pd.notna(r.get("note")) else "")) for _, r in edited.iterrows()
                 if pd.notna(r["item"]) and pd.notna(r["amount"]) and pd.notna(r["category"])
                 and float(r["amount"]) > 0 and str(r["item"]).strip()]
    if not item_rows:
        st.warning(t("Add at least one item."))
        return [], [], False
    groups = {}
    for _, amt, label, _n in item_rows:
        groups[label] = round(groups.get(label, 0.0) + amt, 2)
    items_sum = round(sum(groups.values()), 2)
    diff = round(float(total) - items_sum, 2)          # < 0: discount / voucher,  > 0: delivery, service charge, tax
    ok = True
    if abs(diff) > 0.005:
        if total > 0 and abs(diff) <= 0.7 * max(items_sum, float(total)):
            groups = _spread(groups, diff)
            ok = all(v > 0 for v in groups.values())
            if abs(diff) <= 0.10:
                st.caption(t("Rounding of {d} is spread across the categories.", d=ui.money(abs(diff))))
            elif diff < 0:
                st.info(t("Discount or voucher of {d} detected: the items add up to {s} but you paid {tot}. "
                          "It is spread across the categories in proportion to their amounts.",
                          d=ui.money(abs(diff)), s=ui.money(items_sum), tot=ui.money(total)))
            else:
                st.info(t("Extra charges of {d} (delivery, service charge, tax) detected: the items add up to {s} but you paid {tot}. "
                          "They are spread across the categories in proportion to their amounts.",
                          d=ui.money(diff), s=ui.money(items_sum), tot=ui.money(total)))
        else:
            ok = False
            st.warning(t("The items add up to {s} but the receipt total is {tot}. Fix the items or the total.",
                         s=ui.money(items_sum), tot=ui.money(total)))
    if ok:
        st.markdown(f"**{t('Transactions that will be saved')}**")
        st.dataframe(pd.DataFrame({t("Category"): list(groups.keys()), "RM": list(groups.values())}),
                     hide_index=True, width="stretch")
    return item_rows, list(groups.items()), ok


# ------------------------------------------------------------------------- OCR upload
if _view == "ocr":
    online = ui.online_status()
    st.caption(t("Receipts are read by Gemini AI and need an internet connection. Offline, use Manual entry.")
               + "  " + (t("You are online.") if online else t("You are offline.")))
    source = st.radio(t("Image source"), [t("Upload file"), t("Take a photo")], horizontal=True)
    img_file = (st.file_uploader(t("Receipt image (JPEG or PNG, up to 10 MB)"), type=["jpg", "jpeg", "png"])
                if source == t("Upload file") else st.camera_input(t("Take a photo of the receipt")))
    st.caption(t("Use a photo of a receipt or bill only. Other photos cannot be read."))

    if img_file is not None:
        data = img_file.getvalue()
        fname = getattr(img_file, "name", "camera.jpg") or "camera.jpg"
        sig = (fname, len(data))
        if st.session_state.get("_scan_sig") != sig:          # a different photo: forget the old "could not read" message
            st.session_state["_scan_sig"] = sig
            st.session_state.pop("_scan_unavailable", None)
        ok, msg = receipt_manager.validate_upload(fname, len(data))
        if not ok:
            st.error(t(msg))
        else:
            st.image(data, caption=fname, width=320)
            if st.button(t("Extract transaction details"), type="primary"):
                with st.spinner(t("Reading receipt...")):
                    try:
                        mine = db.get_categories(uid)
                        # 1. Gemini reads the receipt  2. merchant model guesses the category  3. items decide it when available
                        names = [c["category_name"] for c in mine]
                        res = ocr_module.extract_receipt(data, categories=names)
                        # personal memory: the user's own earlier choices beat the general model (src/personal.py)
                        res["items"] = personal.apply_item_memory(uid, res.get("items"), names)
                        mem = personal.merchant_memory(uid, res["merchant"])
                        if mem:
                            cat_name, conf = mem["name"], 1.0
                            res["remembered_shop"] = mem
                            res["category_id"] = mem["id"]
                        else:
                            cat_name, conf = classifier.predict_with_confidence(res["merchant"])
                            res["category_id"] = db.category_uuid(cat_name)
                        res["confidence"] = conf
                        res["suggestion"] = preprocessor.suggest_split(res.get("items"), res["amount"], cat_name)
                        sug = res["suggestion"]
                        if sug:                                   # category decided from the ITEMS
                            name_to_id = {c["category_name"]: c["id"] for c in mine}
                            res["category_id"] = name_to_id.get(sug["rows"][0][0], res["category_id"])
                            res["confidence"] = 1.0
                        st.session_state["ocr_result"] = {**res, "file_name": fname, "data": data,
                                                          "uid": uuid.uuid4().hex[:8]}
                        st.session_state.pop("_scan_unavailable", None)   # this read worked: drop the old message
                    except ocr_module.NotAReceipt as e:
                        st.session_state.pop("ocr_result", None)
                        st.warning(t(str(e)))
                    except ocr_module.ScanUnavailable as e:
                        st.session_state.pop("ocr_result", None)
                        st.session_state["_scan_unavailable"] = str(e)
                    except Exception as e:
                        st.session_state.pop("ocr_result", None)
                        st.error(f"{t('Extraction failed')}: {e}")

    if img_file is None:
        st.session_state.pop("_scan_unavailable", None)
    if st.session_state.get("_scan_unavailable"):
        st.warning(t(st.session_state["_scan_unavailable"]))
        if st.button(t("Use manual entry")):
            st.session_state.pop("_scan_unavailable", None)
            st.session_state["_view_rc_view"] = "manual"
            for k in [k for k in st.session_state if k.startswith("rc_view_")]:
                del st.session_state[k]               # let the section buttons show the new choice
            st.rerun()

    res = st.session_state.get("ocr_result")
    if res:
        k = res.get("uid", "0")
        st.divider()
        st.success(f"{t('Extracted with')}: **Gemini AI** ({res['seconds']} s)")
        n_rem = sum(1 for i in (res.get("items") or []) if i.get("remembered"))
        if res.get("remembered_shop") or n_rem:
            st.info(t("IPECS used your earlier choices: {shop}{items}",
                      shop=(t("this shop was {c} {n} time(s) before. ", c=ui.cat_label(res["remembered_shop"]["name"]),
                              n=res["remembered_shop"]["times"]) if res.get("remembered_shop") else ""),
                      items=(t("{n} item(s) categorised like last time.", n=n_rem) if n_rem else "")))
        if res.get("note"):
            st.info(res["note"])
        if not res.get("complete"):
            st.warning(t("Some fields could not be read reliably. Please complete them below."))
        if res.get("confidence", 1.0) < LOW_CONFIDENCE_THRESHOLD:
            st.warning(t("Low confidence: the suggested category may be wrong (it is based on the merchant name only). Please check it."))
        sug = res.get("suggestion")
        items = res.get("items") or []
        if items:
            st.info(t("Gemini read the items on this receipt. Each item has its own category - please review them."))
        st.caption(t("Please check and correct the values before saving."))

        # CONFIRMATION FORM: the user checks and corrects what was read before anything is saved (FR04)
        merchant = st.text_input(t("Merchant"), value=res["merchant"], key=f"cf_m_{k}")
        c1, c2 = st.columns(2)
        tx_date = c1.date_input(t("Date"), value=res["date"], key=f"cf_d_{k}")
        if res.get("date_text"):
            c1.caption(t("Printed on the receipt: {d}", d=res["date_text"]))
        if (date.today() - tx_date).days < 0 or (date.today() - tx_date).days > 400:
            c1.warning(t("This date looks unusual ({d}). Please check it.", d=str(tx_date)))
        with c2:
            amount = ui.money_input(t("Total amount (RM)"), value=float(res["amount"]), key=f"cf_a_{k}")
        default_label = id_to_label.get(res["category_id"], labels[0])
        use_items = bool(items) and not st.checkbox(t("Ignore the items and save as a single transaction"), key=f"cf_ign_{k}")
        rows, split_ok, cat_label = None, True, None
        if use_items:
            item_rows, groups, items_ok = item_editor(f"cf_{k}", items, amount, default_label)
        else:
            cat_label = st.selectbox(t("Category"), labels, index=_category_index(res["category_id"]), key=f"cf_c_{k}")
        ui.new_category_box(uid, "rc")          # a missing category can be created here (also on mobile)
        c3, c4 = st.columns(2)
        save = c3.button(t("Confirm and save"), type="primary", key=f"cf_save_{k}")
        cancel = c4.button(t("Discard"), key=f"cf_cancel_{k}")

        if save:
            if not merchant.strip() or amount <= 0:
                st.error(t("Merchant and a positive amount are required."))
            elif use_items and not items_ok:
                st.error(t("Please fix the items so they add up to the receipt total."))
            elif ui.budget_gate(uid, [(cats[l], a) for l, a in (groups if use_items else
                                      (rows if rows is not None else [(cat_label, amount)]))], tx_date, "scan"):
                # SAVE: image file -> receipt row -> one transaction per category (+ item rows) -> re-check anomalies
                rel = receipt_manager.save_image(uid, res["file_name"], res["data"])
                rid = db.add_receipt(uid, rel, res["file_name"], res["raw_text"], res["engine"])
                if use_items:
                    tx_ids = {}
                    for label, amt in groups:
                        tx_ids[label] = db.add_transaction(uid, merchant, tx_date, amt, cats[label],
                                                           is_manual=False, receipt_id=rid)
                    for name, amt, label, note in item_rows:
                        db.add_item(uid, tx_ids[label], rid, name, amt, cats[label], note=note)
                    msg = t("{n} transactions saved with {m} items.", n=len(groups), m=len(item_rows))
                else:
                    parts = rows if rows is not None else [(cat_label, amount)]
                    for label, amt in parts:
                        db.add_transaction(uid, merchant, tx_date, amt, cats[label], is_manual=False, receipt_id=rid,
                                           predicted_category_id=(cats[labels[_category_index(res["category_id"])]]
                                                                  if rows is None else None))
                    msg = (t("{n} transactions saved.", n=len(parts)) if len(parts) > 1 else t("Transaction saved."))
                analytics.detect_anomalies(uid)
                st.session_state.pop("ocr_result", None)
                st.session_state["flash_ocr"] = msg
                st.rerun()
        if cancel:
            st.session_state.pop("ocr_result", None)
            st.rerun()
    elif st.session_state.get("flash_ocr"):
        st.success(st.session_state.pop("flash_ocr"))

# ------------------------------------------------------------------------- manual entry
if _view == "manual":
    st.caption(t("Record a transaction without a receipt. Type the shop name and IPECS suggests the category; change it if it is wrong."))
    n = st.session_state.setdefault("manual_n", 0)          # bumping it clears the form after a save
    if st.session_state.get("manual_flash"):
        text, low = st.session_state.pop("manual_flash")
        st.success(text)
    merchant = st.text_input(t("Merchant"), key=f"man_m_{n}", placeholder=t("e.g. Tealive, Petronas, Mydin"))
    c1, c2 = st.columns(2)
    tx_date = c1.date_input(t("Date"), value=date.today(), key=f"man_d_{n}")
    with c2:
        amount = ui.money_input(t("Amount (RM)"), value=0.0, key=f"man_a_{n}")
    # SUGGESTION, shown before saving: the user's own earlier choice for this shop first, else Naive Bayes on the name
    sug_id, sug_note, low_conf = None, "", False
    if merchant.strip():
        mem = personal.merchant_memory(uid, merchant)
        if mem and mem["id"] in id_to_label:
            sug_id = mem["id"]
            sug_note = t("Suggested from your earlier choice for this shop ({n} time(s)).", n=mem["times"])
        else:
            cat_name, conf = classifier.predict_with_confidence(merchant)
            if db.category_uuid(cat_name) in id_to_label:
                sug_id, low_conf = db.category_uuid(cat_name), conf < LOW_CONFIDENCE_THRESHOLD
                sug_note = (t("Suggested from the shop name ({p:.0f}% sure).", p=conf * 100) +
                            (" " + t("Not sure: please check it.") if low_conf else ""))
    ck = f"man_c_{n}"
    if st.session_state.get(f"{ck}_for") != merchant.strip().lower():   # new shop name -> preselect its suggestion
        st.session_state[f"{ck}_for"] = merchant.strip().lower()
        if sug_id:
            st.session_state[ck] = id_to_label[sug_id]
    cat_choice = st.selectbox(t("Category"), labels, key=ck)
    if sug_note:
        (st.warning if low_conf else st.caption)(sug_note)
    ui.new_category_box(uid, "rc")              # a missing category can be created here (also on mobile)
    go = st.button(t("Save transaction"), type="primary", key=f"man_save_{n}")
    if go:
        if not merchant.strip() or amount <= 0:
            st.error(t("Merchant and a positive amount are required."))
        else:
            cid = cats[cat_choice]
            if not ui.budget_gate(uid, [(cid, amount)], tx_date, "manual"):
                st.stop()                                 # first press over budget: warning shown, nothing saved
            # predicted_category_id = what IPECS suggested; if the user changed it, that is a correction the
            # Admin Panel counts and retraining learns from
            db.add_transaction(uid, merchant, tx_date, amount, cid, is_manual=True, predicted_category_id=sug_id)
            text = f"{t('Transaction saved.')} {t('Category')}: {id_to_label[cid]}"
            analytics.detect_anomalies(uid)
            st.session_state["manual_flash"] = (text, low_conf)
            st.session_state["manual_n"] = n + 1
            st.rerun()

# ------------------------------------------------------------------------- gallery
if _view == "gallery":
    receipts = db.get_receipts(uid)
    if not receipts:
        st.markdown(ui.empty(t("No receipts saved yet."), t("Scanned receipts appear here with their photo.")),
                    unsafe_allow_html=True)
    cols = st.columns(3)
    for i, r in enumerate(receipts):
        with cols[i % 3]:
            with st.container(key=f"card_rc_{r['id']}"):
                if r["tx_count"]:
                    st.markdown(ui.row_html("", r["tx_merchant"], ui.local_time(r["upload_date"], False),
                                            ui.money(r["tx_amount"]), flat=True), unsafe_allow_html=True)
                img = receipt_manager.read_image_bytes(r["file_path"])
                try:
                    if not img:
                        raise ValueError("missing")
                    st.image(img, width="stretch")
                except Exception:                                # missing or corrupt image file
                    st.caption(t("Image file not found on this device."))
                if r["tx_count"] > 1:
                    st.caption(t("Saved as {n} transactions (one per category).", n=r["tx_count"]))
                with st.popover(t("Replace or delete"), width="stretch"):
                    new_img = st.file_uploader(t("New image"), type=["jpg", "jpeg", "png"], key=f"rep_{r['id']}")
                    if new_img and st.button(t("Replace image"), key=f"repbtn_{r['id']}"):
                        d = new_img.getvalue()
                        ok, msg = receipt_manager.validate_upload(new_img.name, len(d))
                        if ok:
                            rel = receipt_manager.replace_image(uid, r["file_path"], new_img.name, d)
                            db.update_receipt(r["id"], uid, file_path=rel, original_filename=new_img.name)
                            st.rerun()
                        else:
                            st.error(t(msg))
                    if st.button(t("Delete receipt"), key=f"del_{r['id']}"):
                        receipt_manager.delete_image(r["file_path"])
                        db.delete_receipt(r["id"], uid)
                        st.rerun()
