"""Module 9: Sync Management - online/offline state, last sync, pending changes, conflicts, Sync Now."""
import pandas as pd
import streamlit as st

from src import db_manager as db, sync_manager
from utils import ui
from utils.i18n import t

user = ui.require_login()
uid = user["id"]
s = sync_manager.status(uid)

actions = ui.page_header(t("Sync status"), t("Your data is kept on this laptop and copied to your Supabase cloud when you are online."))
with actions:
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button(t("Sync now"), type="primary", icon=":material/sync:", disabled=not s["configured"], key="sync_go"):
            with st.spinner(t("Synchronising...")):
                st.session_state["last_sync_result"] = sync_manager.sync_now(uid)
            st.rerun()

st.markdown(ui.kpis([
    (t("Connection"), t("Online") if s["online"] else t("Offline"), "", "brand" if s["online"] else ""),
    (t("Last sync"), ui.local_time(s["last_sync"]) if s["last_sync"] else t("Never"), "", "sm"),
    (t("Waiting to sync"), s["pending"], "", ""),
    (t("Conflicts"), s["conflict_count"], "", "")]), unsafe_allow_html=True)

if not s["configured"]:
    st.info(t("Supabase is not configured. IPECS works fully offline; add SUPABASE_URL and SUPABASE_KEY to .env to enable synchronisation."))

res = st.session_state.get("last_sync_result")
if res:
    (st.success if res["ok"] else st.warning)(res["message"])
    for c in res["conflicts"]:
        st.warning(t("Conflict on {tbl} record {rid}: the {kept} version was kept (last-write-wins).",
                     tbl=c["table"], rid=c["record_id"][:8], kept=t(c["kept"])))

with st.container(key="box_conflicts"):
    st.markdown(ui.sec(t("Conflicts and the version kept")), unsafe_allow_html=True)
    if not s["conflicts"]:
        st.markdown(ui.empty(t("No conflicts.")), unsafe_allow_html=True)
    else:
        st.dataframe(pd.DataFrame({t("Table"): [c["table_name"] for c in s["conflicts"]],
                                   t("Record"): [c["record_id"][:8] for c in s["conflicts"]],
                                   t("Kept version"): [t(c["kept"]) if c["kept"] else "—" for c in s["conflicts"]],
                                   t("Local time"): [ui.local_time(c["local_updated_at"]) for c in s["conflicts"]],
                                   t("Remote time"): [ui.local_time(c["remote_updated_at"]) for c in s["conflicts"]]}),
                     width="stretch", hide_index=True)

with st.expander(t("Every record and its sync status")):
    entries = db.get_sync_entries(uid)
    if not entries:
        st.caption(t("No records tracked yet."))
    else:
        f = st.selectbox(t("Filter"), [t("All"), "pending", "synced", "conflict"])
        shown = [e for e in entries if f == t("All") or e["sync_status"] == f]
        st.dataframe(pd.DataFrame({t("Table"): [e["table_name"] for e in shown],
                                   t("Record"): [e["record_id"][:8] for e in shown],
                                   t("Operation"): [e["operation"] for e in shown],
                                   t("Status"): [e["sync_status"] for e in shown],
                                   t("Local change"): [ui.local_time(e["local_updated_at"]) for e in shown],
                                   t("Synced at"): [ui.local_time(e["synced_at"]) for e in shown]}),
                     width="stretch", hide_index=True)
st.caption(t("Sync runs automatically once when you log in (if configured and online) and whenever you press Sync now."))
