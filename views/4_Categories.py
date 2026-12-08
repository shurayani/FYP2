"""Module 4: Expense Category Management - the system categories (read-only) + the user's own categories."""
import streamlit as st

from src import db_manager as db
from utils import ui
from utils.i18n import t

user = ui.require_login()
uid = user["id"]

summary = db.category_summary(uid)
system = [c for c in summary if c["is_system"]]
custom = [c for c in summary if not c["is_system"]]
all_cats = db.get_categories(uid)


def _new_category():
    name = st.text_input(t("New category name"), placeholder=t("e.g. Rent"), key="nc_name")
    if st.button(t("Create category"), type="primary", width="stretch", key="nc_ok"):
        if len(name.strip()) < 2:
            st.error(t("Please enter a category name."))
        elif db.category_name_taken(name, uid):
            st.error(t("A category with that name already exists."))
        else:
            db.add_category(name, uid)
            st.session_state["cat_flash"] = t("Category created.")
            st.rerun()


def _edit_category(c):
    new_name = st.text_input(t("Name"), value=c["category_name"], key=f"rn_{c['id']}")
    if st.button(t("Rename"), type="primary", width="stretch", key=f"rnb_{c['id']}"):
        if new_name.strip() and new_name.strip().lower() != c["category_name"].lower() and db.category_name_taken(new_name, uid):
            st.error(t("A category with that name already exists."))
        elif new_name.strip():
            db.rename_category(c["id"], new_name, uid)
            st.session_state["cat_flash"] = t("Category renamed.")
            st.rerun()
    st.divider()
    fallbacks = {ui.cat_label(x["category_name"]): x["id"] for x in all_cats if x["id"] != c["id"]}
    fb = None
    if c["tx_count"]:
        st.caption(t("{n} transaction(s) use this category. When it is deleted they move to the category you choose here, so no spending is lost.", n=c["tx_count"]))
        fb = st.selectbox(t("Move them to"), list(fallbacks.keys()), key=f"fb_{c['id']}")
    if st.button(t("Delete category"), width="stretch", key=f"cd_{c['id']}"):
        db.delete_category(c["id"], uid, reassign_to=fallbacks[fb] if fb else None)
        st.session_state["cat_flash"] = t("Category deleted.")
        st.rerun()


actions = ui.page_header(t("Categories"), t("Standard categories are the same for every user. Your own categories are only for you."))
with actions:
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button(t("New category"), type="primary", icon=":material/add:", key="cat_new"):
            st.dialog(t("New category"))(_new_category)()
if st.session_state.get("cat_flash"):
    st.success(st.session_state.pop("cat_flash"))

left, right = st.columns(2, gap="large")
with left:
    st.markdown(ui.sec(t("Standard categories")), unsafe_allow_html=True)
    for c in system:
        st.markdown(ui.row_html(ui.badge(c["category_name"]), ui.cat_label(c["category_name"]),
                                t("{n} transaction(s)", n=c["tx_count"]), ui.money(c["total"]), "", flat=True),
                    unsafe_allow_html=True)
with right:
    st.markdown(ui.sec(t("Your categories")), unsafe_allow_html=True)
    if not custom:
        st.markdown(ui.empty(t("None yet."), t("Create one for things like rent or a hobby.")), unsafe_allow_html=True)
    for c in custom:
        with st.container(key=f"card_li_cat_{c['id']}"):
            r1, r2 = st.columns([4, 1], vertical_alignment="center")
            r1.markdown(ui.row_html(ui.badge(c["category_name"]), c["category_name"], t("{n} transaction(s)", n=c["tx_count"]),
                                    ui.money(c["total"]), ""), unsafe_allow_html=True)
            if r2.button(t("Edit"), key=f"cedit_{c['id']}", width="stretch", icon=":material/edit:"):
                st.dialog(t("Edit category"))(_edit_category)(c)
