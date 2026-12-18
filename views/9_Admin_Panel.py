"""Admin Panel (FR14). The administrator manages the SYSTEM, not the users' money:
  * Accounts   - who can use IPECS: deactivate, reactivate, delete, reset password, reactivation requests
  * System     - is scanning and sync working (real, timed tests), how much IPECS is used (counts only),
                 the anomaly threshold for everyone
  * Categories - the standard categories every user sees
  * Classifier - retrain the category models with what users saved, checked before and after, with Undo
The admin never sees a user's transactions, amounts, shops or alerts (privacy, Section 5.8).
Access is enforced by a session role check (NFR09)."""
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from src import admin_accounts, admin_stats, auth, db_manager as db
from utils import ui
from utils.i18n import t

user = ui.require_login(admin_only=True)


def _push_users(user_ids):
    """Send the users' changed records (e.g. a renamed personal category) to Supabase IN THE BACKGROUND.
    Whatever fails stays pending and goes at the next sync."""
    ids = [u_ for u_ in set(user_ids) if u_]
    if not ids:
        return

    def _work():
        try:
            from src import sync_manager
            if not sync_manager.check_connection()[0]:
                return
            for uid_ in ids:
                try:
                    sync_manager.push_pending(uid_, {"pushed": 0, "pulled": 0, "conflicts": []})
                except Exception:
                    pass
        except Exception:
            pass
    import threading
    threading.Thread(target=_work, daemon=True).start()


def _push_system_categories():
    """Send system categories (created / renamed / deleted by the admin) to Supabase now."""
    try:
        from src import sync_manager
        if sync_manager.check_connection()[0]:
            sync_manager.ensure_remote_system_categories()
    except Exception:
        pass                                       # sent with the next sync of any user


actions = ui.page_header(t("Admin Panel"), t("Manage accounts, standard categories and the category models, and check that the system works."))
if st.session_state.get("adm_flash"):
    st.success(st.session_state.pop("adm_flash"))

from src import cloud_mode as _cloud_mode
_n_req = len(admin_accounts.list_requests("pending"))
_views = {"users": t("Accounts") + (f" ({_n_req})" if _n_req else ""), "sys": t("System"),
          "cat": t("Categories"), "model": t("Classifier")}
if _cloud_mode.enabled():                          # diagnosis section: cloud version only
    _views["cloud"] = "Cloud / Sync check"
_view = ui.view_switcher("admin_view", _views, "users")


def _box(key, title, why=None):
    """A white card with a section label and one line on what the admin does with it."""
    c = st.container(key=f"box_adm_{key}")
    c.markdown(ui.sec(title), unsafe_allow_html=True)
    if why:
        c.caption(why)
    return c


def _source_note(src):
    st.caption(t("Read from Supabase: accounts from every device (laptop and phone).") if src == "supabase" else
               t("Supabase cannot be reached: showing the accounts on this laptop only. Changes are sent at the next sync."))


def _sent_msg(sent, done):
    return done + " " + (t("Saved in Supabase: every device sees it now.") if sent else
                         t("Saved on this laptop only (offline); it goes to Supabase at the next sync."))


# ------------------------------------------------------------------ accounts
def _delete_account(u):
    st.warning(t("This deletes {u} and ALL their records (transactions, receipts and images, budgets, bills, splits, "
                 "forecasts, personal categories) on every device. It cannot be undone.", u=u["username"]))
    st.caption(t("Use Deactivate instead if the person may come back: their records are kept."))
    typed = st.text_input(t("Type the username to confirm"), key=f"del_typed_{u['id']}")
    if st.button(t("Delete for good"), type="primary", width="stretch", disabled=typed.strip() != u["username"],
                 key=f"del_go_{u['id']}"):
        with st.spinner(t("Deleting...")):
            res = admin_accounts.delete_account(u["id"])
        if res["error"] and res["error"] != "offline":
            st.error(t("Could not delete: {e}", e=res["error"]))
            return
        st.session_state["adm_flash"] = (t("{u} was deleted.", u=u["username"]) + " " +
                                         (t("Removed from Supabase and this laptop.") if res["remote"] else
                                          t("Supabase could not be reached: deleted on this laptop only. Delete it again when online.")))
        st.rerun()


def _manage_user(u):
    st.markdown(ui.row_html(f"<span class='tx-badge' style='background:var(--brand);border-radius:50%'>{ui._esc(u['username'][:1].upper())}</span>",
                            u["username"], u["email"], "", "", ui.pill(t("Active"), "green") if u["is_active"] else ui.pill(t("Deactivated"), "grey"),
                            flat=True), unsafe_allow_html=True)
    st.markdown(f"<div class='tx-info'><span>{t('Created')}</span><span>{ui._esc(ui.local_time(u['created_at']))}</span>"
                f"<span>{t('Last change')}</span><span>{ui._esc(ui.local_time(u.get('updated_at')))}</span>"
                f"<span>ID</span><span>{u['id'][:8]}</span></div>", unsafe_allow_html=True)
    b1, b2 = st.columns(2)
    if u["is_active"]:
        if b1.button(t("Deactivate"), width="stretch", key=f"mu_off_{u['id']}", icon=":material/block:",
                     help=t("The person cannot log in on any device. Records are kept.")):
            sent = admin_accounts.set_active(u["id"], False)
            st.session_state["adm_flash"] = _sent_msg(sent, t("{u} was deactivated.", u=u["username"]))
            st.rerun()
    elif b1.button(t("Reactivate"), width="stretch", type="primary", key=f"mu_on_{u['id']}", icon=":material/check_circle:"):
        sent = admin_accounts.set_active(u["id"], True)
        st.session_state["adm_flash"] = _sent_msg(sent, t("{u} was reactivated.", u=u["username"]))
        st.rerun()
    if b2.button(t("Reset password"), width="stretch", key=f"mu_pw_{u['id']}", icon=":material/key:",
                 help=t("Gives the user a new temporary password.")):
        if db.get_user(u["id"]) is None:            # registered on the phone, not on this laptop yet
            from src import sync_manager
            try:
                row = sync_manager.get_client().table("users").select("*").eq("id", u["id"]).limit(1).execute().data
                if row:
                    db.apply_remote_row("users", row[0])
            except Exception:
                pass
        if db.get_user(u["id"]) is None:
            st.error(t("Supabase cannot be reached, so the password cannot be changed now."))
        else:
            temp = auth.reset_password(u["id"])
            from src import sync_manager
            try:
                sync_manager.push_pending(u["id"], {"pushed": 0, "pulled": 0, "conflicts": []})
            except Exception:
                pass
            st.success(t("New temporary password for {u} (shown only once, give it to the user):", u=u["username"]))
            st.code(temp)
    with st.expander(t("Delete account"), icon=":material/delete:"):
        _delete_account(u)


if _view == "users":
    users, src = admin_accounts.list_accounts()
    requests_ = admin_accounts.list_requests("pending")
    st.markdown(ui.kpis([(t("Accounts"), len(users), "", "brand"),
                         (t("Active"), sum(1 for u in users if u["is_active"]), "", ""),
                         (t("Deactivated"), sum(1 for u in users if not u["is_active"]), "", ""),
                         (t("Requests waiting"), len(requests_), "", "")]), unsafe_allow_html=True)
    if requests_:
        with _box("requests", t("Reactivation requests"), t("A deactivated user asked to use IPECS again (from the login page). Approve to reactivate the account.")):
            for r in requests_:
                r1, r2, r3 = st.columns([5, 1.3, 1.3], vertical_alignment="center")
                r1.markdown(ui.row_html(f"<span class='tx-badge' style='background:var(--brand);border-radius:50%'>{ui._esc(r['username'][:1].upper())}</span>",
                                        r["username"], (f"“{r['message']}” · " if r.get("message") else "") + ui.local_time(r["created_at"]),
                                        "", "", ui.pill(t("Waiting"), "amber"), flat=True), unsafe_allow_html=True)
                if r2.button(t("Approve"), type="primary", key=f"rq_ok_{r['id']}", width="stretch"):
                    sent = admin_accounts.answer_request(r, True)
                    st.session_state["adm_flash"] = _sent_msg(sent, t("{u} was reactivated.", u=r["username"]))
                    st.rerun()
                if r3.button(t("Reject"), key=f"rq_no_{r['id']}", width="stretch"):
                    admin_accounts.answer_request(r, False)
                    st.session_state["adm_flash"] = t("Request from {u} rejected. The account stays deactivated.", u=r["username"])
                    st.rerun()
    with _box("users", t("Accounts"), t("Who can use IPECS. Deactivate an account that is misused, reset a password when someone is locked out, delete an account when the person asks for their data to be removed.")):
        n1, n2 = st.columns([5, 1], vertical_alignment="center")
        with n1:
            _source_note(src)
        if n2.button(t("Refresh"), icon=":material/refresh:", width="stretch", key="acc_refresh"):
            admin_accounts.forget_connection()
            st.rerun()
        q = st.text_input(t("Search users"), placeholder=t("Search by username or email"), label_visibility="collapsed")
        shown = [u for u in users if q.lower() in u["username"].lower() or q.lower() in (u["email"] or "").lower()]
        if not shown:
            st.markdown(ui.empty(t("No users found.")), unsafe_allow_html=True)
        for u in reversed(shown):                   # newest first
            html = ui.row_html(f"<span class='tx-badge' style='background:var(--brand);border-radius:50%'>{ui._esc(u['username'][:1].upper())}</span>",
                               u["username"], f"{u['email']} · {t('created')} {ui.local_time(u['created_at'])}", "", "",
                               ui.pill(t("Active"), "green") if u["is_active"] else ui.pill(t("Deactivated"), "grey"), flat=True)
            if ui.clickable_row(f"user_{u['id']}", html):
                st.dialog(t("Manage account"))(_manage_user)(u)

# ------------------------------------------------------------------ system
if _view == "sys":
    from src import sync_manager
    from utils import gemini_helper, settings
    c1, c2 = st.columns([2, 3], gap="medium")
    with c1:
        with _box("status", t("Is everything working?"), t("Each test sends a real request now and shows how long it took. If one fails, users cannot scan receipts (Gemini) or sync and use the phone version (Supabase).")):
            st.markdown(ui.row_html("", t("Database on this laptop"), "SQLite", "", "", ui.pill(t("OK"), "green"), flat=True)
                        + ui.row_html("", "Gemini", t("Receipt scanning"), "", "",
                                      ui.pill(t("Key set"), "green") if gemini_helper.is_configured() else ui.pill(t("No key"), "red"), flat=True)
                        + ui.row_html("", "Supabase", t("Accounts, sync and the phone version"), "", "",
                                      ui.pill(t("Key set"), "green") if sync_manager.is_configured() else ui.pill(t("No key"), "red"), flat=True),
                        unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            if b1.button(t("Test Gemini"), width="stretch", icon=":material/bolt:"):
                with st.spinner(t("Asking Gemini...")):
                    g = admin_stats.gemini_test()
                if g["ok"]:
                    st.success(t("Gemini answered in {s} s. Receipt scanning works.", s=g["seconds"]))
                else:
                    st.error(t("Gemini did not answer: {e}. Users are asked to use manual entry until this is fixed.", e=g["error"]))
                st.caption(t("Model {m} · reply: “{r}” · {s} s", m=g["model"], r=g["reply"] or "—", s=g["seconds"]))
            if b2.button(t("Test Supabase"), width="stretch", icon=":material/cloud_done:"):
                with st.spinner(t("Reading and writing a test row...")):
                    s_ = admin_stats.supabase_test()
                admin_accounts.forget_connection()          # the other numbers check the connection again
                if s_["ok"]:
                    st.success(t("Supabase works: read in {r} ms, write and read back in {w} ms.", r=s_["read_ms"], w=s_["write_ms"]))
                    st.caption(t("{n} user account(s) in Supabase.", n=s_["accounts"]))
                else:
                    st.error(t("Supabase test failed: {e}", e=s_["error"]))
    with c2:
        with _box("gemini", t("Receipts scanned per day"), t("Every scan is one Gemini request. If the busiest day gets close to the plan's daily limit, set GEMINI_FALLBACK_MODEL or move to a paid plan.")):
            per_day = admin_stats.scans_per_day(30)
            st.markdown(ui.kpis([(t("Today"), per_day.get(date.today().isoformat(), 0), "", ""),
                                 (t("Busiest day"), max(per_day.values()) if per_day else 0, "", ""),
                                 (t("Last 30 days"), sum(per_day.values()), "", "")]), unsafe_allow_html=True)
            if per_day:
                fig = px.bar(pd.DataFrame({"date": list(per_day), "scans": list(per_day.values())}), x="date", y="scans",
                             labels={"date": "", "scans": ""}, color_discrete_sequence=[ui.CHART_COLORS[0]])
                fig.update_layout(height=200, margin=dict(t=5, b=5))
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with _box("usage", t("How much IPECS is used (last 6 months)"), t("Counts of records added, all users together. A sudden drop to zero usually means login, scanning or sync is broken.")):
        from src import analytics
        tx_m, rc_m = admin_stats.usage_by_month(6)
        cur = analytics.month_str(date.today())
        months = [analytics.add_months(cur, -i) for i in range(5, -1, -1)]
        short = [ui.month_label(m)[:3] + " " + m[2:4] for m in months]
        act = pd.DataFrame({"month": short * 2, "count": [tx_m.get(m, 0) for m in months] + [rc_m.get(m, 0) for m in months],
                            "type": [t("Transactions added")] * 6 + [t("Receipts scanned")] * 6})
        fig = px.bar(act, x="month", y="count", color="type", barmode="group", labels={"month": "", "count": "", "type": ""},
                     color_discrete_sequence=[ui.CHART_COLORS[0], ui.CHART_COLORS[1]])
        fig.update_layout(height=250, legend=dict(orientation="h", y=1.15), margin=dict(t=10, b=5), bargap=0.35)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with _box("alerts", t("Anomaly threshold for everyone"), t("Users get an alert when a spending amount is unusual for its category (|Z| above the threshold). 'Dismiss' means the user said it was not a problem. If most alerts are dismissed, IPECS warns too often: raise the threshold.")):
        out = admin_stats.alert_outcomes()
        answered = out["reviewed"] + out["dismissed"]
        rate = out["dismissed"] / answered if answered else None
        st.markdown(ui.kpis([(t("Waiting for the user"), out["active"], "", ""), (t("Marked 'looks right'"), out["reviewed"], "", ""),
                             (t("Dismissed"), out["dismissed"], "", ""),
                             (t("Dismiss rate"), f"{rate * 100:.0f}%" if rate is not None else "—", "", "brand")]), unsafe_allow_html=True)
        if rate is not None and answered >= 10:
            (st.warning if rate > 0.5 else st.success)(
                t("More than half of the alerts were dismissed. Consider raising the threshold.") if rate > 0.5
                else t("Most alerts were useful to the users. The threshold can stay."))
        elif rate is not None:
            st.caption(t("Only {n} alert(s) answered so far - wait for at least 10 before changing the threshold.", n=answered))
        if "z_slider" not in st.session_state:
            st.session_state["z_slider"] = float(settings.z_threshold())
        with st.form("z_form", border=False):
            z_new = st.slider(t("Anomaly threshold (|Z| above this creates an alert)"), settings.Z_MIN, settings.Z_MAX,
                              step=0.1, key="z_slider")
            if st.form_submit_button(t("Save threshold"), type="primary"):
                shared = settings.set_z_threshold(z_new)
                st.success(t("Threshold saved: {z}.", z=settings.z_threshold()) + " " +
                           (t("Every device uses it from the user's next saved transaction.") if shared else
                            t("Saved on this laptop only: Supabase could not be reached or supabase_patch_admin.sql was not run.")))

    with _box("backup", t("Back up this laptop's database"), t("Downloads a copy of the local database file (ipecs.db). Supabase keeps its own copy of every record.")):
        from utils.config import DB_PATH
        if DB_PATH.exists():
            st.download_button(t("Download backup"), DB_PATH.read_bytes(), icon=":material/download:",
                               file_name=f"ipecs_backup_{date.today().isoformat()}.db", mime="application/octet-stream")


# ------------------------------------------------------------------ category management
def _new_system_category(summ):
    st.caption(t("Every user will see this category."))
    n = st.text_input(t("Category name"), key="adm_newcat")
    if st.button(t("Create category"), type="primary", width="stretch", key="adm_newcat_ok"):
        if len(n.strip()) < 2:
            st.error(t("Please enter a category name."))
        elif any(c["category_name"].lower() == n.strip().lower() and c["is_system"] for c in summ):
            st.error(t("A category with that name already exists."))
        else:
            db.add_category(n, is_system=True)
            _push_system_categories()
            st.session_state["adm_flash"] = t("Category created.")
            st.rerun()


def _edit_any_category(c):
    st.markdown(f"**{ui._esc(c['category_name'])}** · {t('Standard') if c['is_system'] else t('Personal')} · "
                f"{t('{n} transaction(s)', n=c['tx_count'])}")
    new_name = st.text_input(t("Rename to"), value=c["category_name"], key=f"adm_rn_{c['id']}")
    b1, b2 = st.columns(2)
    if b1.button(t("Rename"), type="primary", width="stretch", key=f"adm_rnb_{c['id']}") and new_name.strip():
        db.rename_category(c["id"], new_name, c["user_id"])
        _push_system_categories() if c["is_system"] else _push_users([c["user_id"]])
        st.session_state["adm_flash"] = t("Category renamed.")
        st.rerun()
    target = None
    if c["tx_count"]:
        others = {ui.cat_label(x["category_name"]): x["id"] for x in db.category_summary_all()
                  if x["is_system"] and x["id"] != c["id"]}
        target = others[st.selectbox(t("Move its {n} transaction(s) to", n=c["tx_count"]), list(others.keys()),
                                     key=f"adm_fb_{c['id']}")]
    if b2.button(t("Delete"), width="stretch", key=f"adm_del_{c['id']}"):
        db.delete_category(c["id"], c["user_id"], reassign_to=target)
        _push_system_categories()
        _push_users([c["user_id"]] if c["user_id"] else [u["id"] for u in db.list_users() if u["role"] == "user"])
        st.session_state["adm_flash"] = t("Category deleted.")
        st.rerun()


if _view == "cat":
    summ = db.category_summary_all()
    with actions:
        with st.container(horizontal=True, horizontal_alignment="right"):
            if st.button(t("New standard category"), type="primary", icon=":material/add:", key="adm_cat_new"):
                st.dialog(t("New standard category"))(_new_system_category)(summ)
    c1, c2 = st.columns([3, 2], gap="medium")
    with c1:
        with _box("catuse", t("Transactions by category"), t("Which categories people really use. Unused ones can be deleted.")):
            used = [c for c in summ if c["tx_count"]]
            if used:
                by_cat = pd.DataFrame({"category": [ui.cat_label(c["category_name"]) for c in used],
                                       "count": [c["tx_count"] for c in used]}).groupby("category", as_index=False).sum()
                fig = px.bar(by_cat.sort_values("count"), x="count", y="category", orientation="h",
                             labels={"count": "", "category": ""}, color_discrete_sequence=[ui.CHART_COLORS[0]])
                fig.update_layout(height=max(220, 32 * len(by_cat)), margin=dict(t=5, b=5))
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                st.markdown(ui.empty(t("No transactions yet.")), unsafe_allow_html=True)
    with c2:
        with _box("catpop", t("Made by several users"), t("When two or more users create a personal category with the same name, it appears here so you can make it a standard category for everyone.")):
            popular = db.popular_custom_categories(2)
            if not popular:
                st.markdown(ui.empty(t("Nothing yet."), t("No personal category name is used by two or more users yet.")), unsafe_allow_html=True)
            for i, pc in enumerate(popular):
                r1, r2 = st.columns([3, 2], vertical_alignment="center")
                r1.markdown(ui.row_html("", pc["name"], t("{u} users made it, {n} transaction(s)", u=pc["users"], n=pc["transactions"]),
                                        flat=True), unsafe_allow_html=True)
                if r2.button(t("Make standard"), key=f"promo_{i}", width="stretch"):
                    sid, hit = db.promote_category(pc["name"], pc["cats"])
                    _push_system_categories()
                    _push_users(hit)
                    st.session_state["adm_flash"] = t("'{c}' is now a standard category for everyone. Users' records were moved to it.", c=pc["name"])
                    st.rerun()
    with _box("catall", t("All categories"), t("Standard categories are seen by every user. The eight built-in ones cannot be changed; standard categories you add can be renamed or deleted. Personal categories belong to one user; their owner is not shown.")):
        order = sorted(summ, key=lambda c: (not c["is_system"], not (c["category_name"] in db.SYSTEM_CATEGORIES), c["category_name"].lower()))
        for c in order:
            protected = c["is_system"] and c["category_name"] in db.SYSTEM_CATEGORIES
            if protected:
                kind, sub_extra = ui.pill(t("Standard"), "green") + ui.pill(t("Built-in"), "grey"), ""
            elif c["is_system"]:
                kind, sub_extra = ui.pill(t("Standard"), "green") + ui.pill(t("Added by admin"), "amber"), ""
            else:
                kind, sub_extra = ui.pill(t("Personal"), "grey"), " · " + t("made by one user")
            html = ui.row_html(ui.badge(c["category_name"]), ui.cat_label(c["category_name"]),
                               t("{n} transaction(s)", n=c["tx_count"]) + sub_extra, "", "", kind, flat=True)
            if protected:
                st.markdown(html, unsafe_allow_html=True)
            elif ui.clickable_row(f"cat_{c['id']}", html):
                st.dialog(t("Edit category"))(_edit_any_category)(c)
        unused = [c for c in summ if not c["tx_count"] and not (c["is_system"] and c["category_name"] in db.SYSTEM_CATEGORIES)]
        if unused and st.button(t("Delete {n} unused categor(ies)", n=len(unused)), help=", ".join(c["category_name"] for c in unused)):
            for c in unused:
                db.delete_category(c["id"], c["user_id"])
            _push_system_categories()
            _push_users({c["user_id"] for c in unused})
            st.rerun()


# ------------------------------------------------------------------ classifier & retraining
def _pct(x):
    return f"{x * 100:.1f}%" if x is not None else "—"


def _show_result(res):
    """Before/after table of one retraining run."""
    rows = []
    for kind in ("merchant", "item"):
        r = res.get(kind)
        if not r:
            continue
        if r.get("reason") == "no_examples":
            verdict = t("No user examples yet - nothing to learn")
        elif r["accepted"]:
            verdict = t("Better or equal: new model in use")
        else:
            verdict = t("Worse: kept the current model")
        rows.append({t("Model"): t(LABELS[kind]), t("User examples"): r["examples"],
                     t("F1 before"): f"{r['f1_before']:.3f}", t("F1 after"): f"{r['f1_after']:.3f}",
                     t("User test before"): _pct(r["user_before"]), t("User test after"): _pct(r["user_after"]),
                     t("Result"): verdict})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


if _view == "model":
    from src import retrain
    from src.retrain import LABELS
    acc = admin_stats.suggestion_accuracy()
    with actions:
        with st.container(horizontal=True, horizontal_alignment="right"):
            go = st.button(t("Retrain and compare"), type="primary", icon=":material/model_training:", key="adm_retrain")
    if go:
        with st.spinner(t("Training and testing both models... (about 10-30 s)")):
            res = retrain.retrain()
        st.session_state["retrain_res"] = res
    st.markdown(ui.kpis([(t("Suggestions kept by users"), f"{acc['kept'] / acc['total'] * 100:.0f}%" if acc["total"] else "—",
                          ui._esc(t("{k} of {n}", k=acc["kept"], n=acc["total"])) if acc["total"] else "", "brand"),
                         (t("Suggestions corrected"), acc["total"] - acc["kept"] if acc["total"] else 0, "", "")]),
                unsafe_allow_html=True)
    res = st.session_state.get("retrain_res")
    if res:
        with _box("res", t("Result of this retraining")):
            _show_result(res)
            st.caption(t("Data: {s}.", s=t("Supabase (all devices)") if res["source"] == "supabase" else t("this laptop only")) + " " +
                       (t("The new model files were shared through Supabase; the phone version loads them within 10 minutes.")
                        if res["published"] else ""))
    with _box("how", t("How the check works")):
        st.markdown(t("1. **Fixed test set**: 20% of the original dataset (seed 42), the same rows every time, so before and after are comparable.  \n"
                      "2. **Before** = trained on the other 80% only. **After** = the same 80% + what users saved (shop names whose suggestion "
                      "they corrected, and every receipt item with its category).  \n"
                      "3. **User test**: 20% of the user examples are held back and used to check whether IPECS learned them (needs 10 or more).  \n"
                      "4. The new model is used only if its F1 is not lower than before by more than 0.01. The old files are kept so you can undo.  \n"
                      "Only the shop or item name and the chosen category are used - not who, how much or when."))
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with _box("corr", t("Most common corrections"), t("IPECS suggested the first category, the user chose the second. If the same correction keeps coming back, retrain.")):
            if acc["corrections"]:
                for c_ in acc["corrections"]:
                    st.markdown(ui.row_html("", f"{ui.cat_label(c_['suggested'])}  →  {ui.cat_label(c_['chosen'])}", "",
                                            t("{n} time(s)", n=c_["times"]), flat=True), unsafe_allow_html=True)
            else:
                st.markdown(ui.empty(t("No suggestion has been corrected so far.")), unsafe_allow_html=True)
    with c2:
        with _box("hist", t("Earlier retraining"), t("Undo puts back the model from before the last accepted retraining.")):
            hist = [h for h in retrain.history() if "merchant" in h][:5]
            if not hist:
                st.markdown(ui.empty(t("Not retrained yet.")), unsafe_allow_html=True)
            for h in hist:
                parts = []
                for kind in ("merchant", "item"):
                    r = h[kind]
                    parts.append(f"{t(LABELS[kind])}: {r['f1_before']:.3f} → {r['f1_after']:.3f} "
                                 + ("✓" if r["accepted"] else "✗"))
                st.markdown(ui.row_html("", h["at"].replace("T", " ")[:16], " · ".join(parts), "", flat=True),
                            unsafe_allow_html=True)
            u1, u2 = st.columns(2)
            for col, kind in ((u1, "merchant"), (u2, "item")):
                if col.button(t("Undo {m}", m=t(LABELS[kind]).lower()), width="stretch", key=f"undo_{kind}",
                              disabled=not retrain.backups(kind)):
                    retrain.undo(kind)
                    st.session_state["adm_flash"] = t("The previous {m} is back in use.", m=t(LABELS[kind]).lower())
                    st.rerun()


# ------------------------------------------------------------------ cloud / sync check
if _view == "cloud":
    if _cloud_mode.enabled():
        from src import cloud_mode
        info = cloud_mode.check()
        c1, c2 = st.columns(2)
        c1.metric("Cloud mode (IPECS_CLOUD)", "ON" if info["cloud_mode"] else "OFF")
        c2.metric("Supabase configured", "Yes" if info["supabase_configured"] else "No")
        st.caption(f"Database on this server: {info['db_path']}")
        c3, c4 = st.columns(2)
        with c3:
            st.markdown(f"**Accounts in this server's database ({len(info['local_users'])})**")
            st.write(", ".join(info["local_users"]) or "none")
        with c4:
            st.markdown(f"**Accounts in Supabase ({len(info['remote_users'])})**")
            if info["remote_error"]:
                st.error("Supabase could not be read: " + info["remote_error"])
            else:
                st.write(", ".join(info["remote_users"]) or "none")
        missing = sorted(set(info["remote_users"]) - set(info["local_users"]))
        if missing:
            st.warning("In Supabase but NOT on this server (cannot log in here yet): " + ", ".join(missing))
        st.markdown("**Last restore from Supabase**")
        st.json(info["last_restore"] or {"note": "no restore has run since this server started"})
        if st.button("Restore from Supabase now", type="primary"):
            with st.spinner("Copying accounts and records from Supabase..."):
                res = cloud_mode.restore_all()
            if res["error"]:
                st.error("Restore failed: " + res["error"])
            else:
                st.success(f"Restored {res['restored']} record(s); {res['failed']} could not be copied.")
            if res["errors"]:
                st.code("\n".join(res["errors"]))
