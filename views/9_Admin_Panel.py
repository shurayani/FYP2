"""Admin Panel (FR14): user management, system overview, category management, transaction oversight.
Access is enforced by a session role check (NFR09)."""
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from src import analytics, auth, db_manager as db
from utils import gemini_helper, ui
from utils.i18n import t

user = ui.require_login(admin_only=True)


def _push_user_change(user_id):
    """Send one user's change (account status, password, alert ...) to Supabase, in the background."""
    _push_users([user_id])


def _push_users(user_ids):
    """Send the users' changed records to Supabase IN THE BACKGROUND, so the admin does not wait for the network
    (one push per user can take a few seconds). Whatever fails stays pending and goes at the next sync."""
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


def _why(text):
    """One line under each section: what the admin learns from it and what to do."""
    st.caption(text)


actions = ui.page_header(t("Admin Panel"), t("Manage users, categories and the classifier, and check that the system is healthy."))
if st.session_state.get("adm_flash"):
    st.success(st.session_state.pop("adm_flash"))

from src import cloud_mode as _cloud_mode
_views = {"users": t("Users"), "sys": t("System"), "cat": t("Categories"),
          "tx": t("Transactions"), "model": t("Classifier")}
if _cloud_mode.enabled():                          # diagnosis section: cloud version only
    _views["cloud"] = "Cloud / Sync check"
_view = ui.view_switcher("admin_view", _views, "users")


def _box(key, title, why=None):
    """A white card with a section label and one line on what the admin learns from it."""
    c = st.container(key=f"box_adm_{key}")
    c.markdown(ui.sec(title), unsafe_allow_html=True)
    if why:
        c.caption(why)
    return c


def _ok_pill(ok, yes=None, no=None):
    return ui.pill(yes or t("OK"), "green") if ok else ui.pill(no or t("Missing"), "red")


# ------------------------------------------------------------------ user management
def _manage_user(u):
    st.markdown(ui.row_html(f"<span class='tx-badge' style='background:var(--brand);border-radius:50%'>{ui._esc(u['username'][:1].upper())}</span>",
                            u["username"], u["email"], "", "", ui.pill(t("Active"), "green") if u["is_active"] else ui.pill(t("Deactivated"), "grey"),
                            flat=True), unsafe_allow_html=True)
    st.markdown(f"<div class='tx-info'><span>{t('Registered')}</span><span>{ui._esc(ui.local_time(u['created_at'], False))}</span>"
                f"<span>{t('Transactions')}</span><span>{u['tx_count']}</span><span>ID</span><span>{u['id'][:8]}</span></div>",
                unsafe_allow_html=True)
    b1, b2 = st.columns(2)
    if u["is_active"]:
        if b1.button(t("Deactivate account"), width="stretch", key=f"mu_off_{u['id']}"):
            auth.set_active(u["id"], False)
            _push_user_change(u["id"])
            st.session_state["adm_flash"] = t("{u} was deactivated.", u=u["username"])
            st.rerun()
    elif b1.button(t("Reactivate account"), width="stretch", type="primary", key=f"mu_on_{u['id']}"):
        auth.set_active(u["id"], True)
        _push_user_change(u["id"])
        st.session_state["adm_flash"] = t("{u} was reactivated.", u=u["username"])
        st.rerun()
    if b2.button(t("Reset password"), width="stretch", key=f"mu_pw_{u['id']}", help=t("Gives the user a new temporary password.")):
        temp = auth.reset_password(u["id"])
        _push_user_change(u["id"])
        st.success(t("New temporary password for {u} (shown only once, give it to the user):", u=u["username"]))
        st.code(temp)


if _view == "users":
    users = [u for u in db.list_users() if u["role"] == "user"]
    with actions:
        with st.container(horizontal=True, horizontal_alignment="right"):
            if st.button(t("Get accounts from Supabase"), icon=":material/cloud_download:", key="adm_pull",
                         help=t("Users who registered on the mobile (hosted) version are stored in Supabase. Copy them and their records to this laptop.")):
                from src import sync_manager
                with st.spinner(t("Copying accounts from Supabase...")):
                    res = sync_manager.pull_all_accounts()
                if res["error"]:
                    st.error(t("Could not reach Supabase: {e}", e=res["error"]))
                else:
                    st.success(t("{a} account(s) checked, {p} record(s) copied.", a=res["accounts"], p=res["pulled"]))
                for line in res["skipped"]:
                    st.warning(line)
    st.markdown(ui.kpis([(t("Registered users"), len(users), "", "brand"),
                         (t("Active"), sum(1 for u in users if u["is_active"]), "", ""),
                         (t("Deactivated"), sum(1 for u in users if not u["is_active"]), "", "")]), unsafe_allow_html=True)
    with _box("users", t("Accounts"), t("Who can use IPECS. Deactivate accounts that are misused or no longer used; reset a password when a user is locked out.")):
        q = st.text_input(t("Search users"), placeholder=t("Search by username or email"), label_visibility="collapsed")
        shown = [u for u in users if q.lower() in u["username"].lower() or q.lower() in u["email"].lower()]
        if not shown:
            st.markdown(ui.empty(t("No users found.")), unsafe_allow_html=True)
        for u in shown:
            html = ui.row_html(f"<span class='tx-badge' style='background:var(--brand);border-radius:50%'>{ui._esc(u['username'][:1].upper())}</span>",
                               u["username"], f"{u['email']} · {t('since')} {ui.local_time(u['created_at'], False)}",
                               t("{n} transaction(s)", n=u["tx_count"]), "",
                               ui.pill(t("Active"), "green") if u["is_active"] else ui.pill(t("Deactivated"), "grey"), flat=True)
            if ui.clickable_row(f"user_{u['id']}", html):
                st.dialog(t("Manage account"))(_manage_user)(u)

# ------------------------------------------------------------------ system overview
if _view == "sys":
    from src import sync_manager
    from utils.config import DB_PATH
    st.markdown(ui.kpis([(t("Total users"), len([u for u in db.list_users() if u["role"] == "user"]), "", "brand"),
                         (t("Total transactions"), db.count_transactions_all(), "", ""),
                         (t("Receipts uploaded"), db.count_receipts_all(), "", ""),
                         (t("Active anomaly alerts"), db.count_active_alerts_all(), "", "")]), unsafe_allow_html=True)
    try:
        db.count_transactions_all()
        db_ok = True
    except Exception:
        db_ok = False
    c1, c2 = st.columns([2, 3], gap="medium")
    with c1:
        with _box("status", t("System status"), t("If something here is not OK, users cannot scan or sync. Test it, then fix the key in .env.")):
            st.markdown(ui.row_html("", t("Database"), "SQLite", "", "", _ok_pill(db_ok, t("OK"), t("Error")), flat=True)
                        + ui.row_html("", t("Gemini API key"), t("Receipt scanning"), "", "", _ok_pill(gemini_helper.is_configured(), t("Configured")), flat=True)
                        + ui.row_html("", "Supabase", t("Sync and mobile accounts"), "", "", _ok_pill(sync_manager.is_configured(), t("Configured")), flat=True),
                        unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            if b1.button(t("Test Gemini"), width="stretch"):
                import time as _time
                t0 = _time.time()
                try:
                    gemini_helper._call([{"text": "Reply with the word OK."}], timeout=15)
                    st.success(t("Gemini answered in {s:.1f} s. Receipt scanning works.", s=_time.time() - t0))
                except Exception as e_:
                    st.error(t("Gemini did not answer: {e}. Users will be asked to use manual entry until this is fixed.", e=e_))
            if b2.button(t("Test Supabase"), width="stretch"):
                ok_, msg_ = sync_manager.check_connection()
                (st.success if ok_ else st.error)(t("Supabase: {m}", m=msg_ or ("OK" if ok_ else "not reachable")))
    with c2:
        with _box("gemini", t("Receipts scanned per day"), t("Every scan is one Gemini request. If the busiest day gets close to your plan's daily limit, set GEMINI_FALLBACK_MODEL or move to a paid plan.")):
            per_day = db.receipts_per_day(30)
            st.markdown(ui.kpis([(t("Today"), per_day.get(date.today().isoformat(), 0), "", ""),
                                 (t("Busiest day"), max(per_day.values()) if per_day else 0, "", ""),
                                 (t("Last 30 days"), sum(per_day.values()), "", "")]), unsafe_allow_html=True)
            if per_day:
                fig = px.bar(pd.DataFrame({"date": list(per_day), "scans": list(per_day.values())}), x="date", y="scans",
                             labels={"date": "", "scans": ""}, color_discrete_sequence=[ui.CHART_COLORS[0]])
                fig.update_layout(height=200, margin=dict(t=5, b=5))
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    all_tx = pd.DataFrame(db.get_transactions())
    with _box("activity", t("Transactions per day (last 90 days)"), t("Shows whether people are using IPECS. A sudden drop to zero usually means sync or login is broken; a spike on one day is often duplicates (see Data quality).")):
        if all_tx.empty:
            st.markdown(ui.empty(t("No transactions yet.")), unsafe_allow_html=True)
        else:
            recent = all_tx[pd.to_datetime(all_tx["date"]) >= pd.Timestamp(date.today() - timedelta(days=90))]
            daily = recent.groupby("date").size().reset_index(name="count")
            fig = px.bar(daily, x="date", y="count", labels={"date": "", "count": ""}, color_discrete_sequence=[ui.CHART_COLORS[0]])
            fig.update_layout(height=230, margin=dict(t=5, b=5))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            last = all_tx.groupby("user_id")["date"].max()
            cutoff = (date.today() - timedelta(days=30)).isoformat()
            quiet = [u for u in db.list_users() if u["role"] == "user" and u["is_active"] and str(last.get(u["id"], "")) < cutoff]
            if quiet:
                st.caption(t("{n} active account(s) with no transaction in 30 days: {names}", n=len(quiet),
                             names=", ".join(u["username"] for u in quiet)))

    with _box("quality", t("Data quality"), t("Mistakes like a receipt saved twice spoil the user's budget, forecast and anomaly check. Flag them so the user sees an alert and can fix or delete the record.")):
        big = st.number_input(t("Treat amounts from RM ... as suspicious"), min_value=100.0, value=2000.0, step=100.0)
        issues = db.data_quality_issues(big)
        labels = {"duplicate": t("Possible duplicates"), "large": t("Very large amounts"), "future": t("Dates in the future")}
        st.markdown(ui.kpis([(labels[k_], len(issues[k_]), "", "") for k_ in labels]), unsafe_allow_html=True)
        found = [(key, r_) for key in labels for r_ in issues[key]]
        if found:
            alert_map = db.alert_status_map()
            st.dataframe(pd.DataFrame({
                t("Problem"): [labels[k_] + (f" (×{r_['n']})" if k_ == "duplicate" else "") for k_, r_ in found],
                t("User"): [r_["username"] for _, r_ in found], t("Date"): [r_["date"] for _, r_ in found],
                t("Merchant"): [r_["merchant"] for _, r_ in found], "RM": [round(r_["amount"], 2) for _, r_ in found],
                t("Alert"): [t(alert_map[r_["id"]]) if r_["id"] in alert_map else "" for _, r_ in found]}),
                width="stretch", hide_index=True)
            todo = list({r_["id"]: (k_, r_) for k_, r_ in found if r_["id"] not in alert_map}.values())
            if todo and st.button(t("Flag all {n} for the users to check", n=len(todo)), type="primary"):
                users_hit = set()
                for _, r_ in todo:
                    db.add_alert(r_["user_id"], r_["id"], 0.0)
                    users_hit.add(r_["user_id"])
                _push_users(users_hit)
                st.success(t("{n} alert(s) created. The users see them under Anomaly Alerts.", n=len(todo)))
        else:
            st.markdown(ui.empty(t("No problems found.")), unsafe_allow_html=True)

    m1, m2 = st.columns(2, gap="medium")
    with m1:
        with _box("recheck", t("Re-check unusual spending for all users"), t("Runs the Z-score check again for every user, e.g. after many records were copied from Supabase.")):
            if st.button(t("Run anomaly check")):
                users_all = [u for u in db.list_users() if u["role"] == "user"]
                new_alerts = 0
                with st.spinner(t("Checking...")):
                    for u in users_all:
                        new_alerts += analytics.detect_anomalies(u["id"])["new_alerts"]
                st.success(t("Checked {n} user(s): {a} new alert(s).", n=len(users_all), a=new_alerts))
    with m2:
        with _box("backup", t("Back up the database"), t("Downloads a copy of the local database file (ipecs.db). Keep it somewhere safe.")):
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
    owners = {u["id"]: u["username"] for u in db.list_users()}
    with _box("catall", t("All categories"), t("Standard categories are seen by every user. The eight built-in ones cannot be changed; standard categories you add can be renamed or deleted. Personal categories belong to one user.")):
        order = sorted(summ, key=lambda c: (not c["is_system"], not (c["category_name"] in db.SYSTEM_CATEGORIES), c["category_name"].lower()))
        for c in order:
            protected = c["is_system"] and c["category_name"] in db.SYSTEM_CATEGORIES
            if protected:
                kind, sub_extra = ui.pill(t("Standard"), "green") + ui.pill(t("Built-in"), "grey"), ""
            elif c["is_system"]:
                kind, sub_extra = ui.pill(t("Standard"), "green") + ui.pill(t("Added by admin"), "amber"), ""
            else:
                kind, sub_extra = ui.pill(t("Personal"), "grey"), f" · {owners.get(c['user_id'], '?')}"
            html = ui.row_html(ui.badge(c["category_name"]), ui.cat_label(c["category_name"]),
                               t("{n} transaction(s)", n=c["tx_count"]) + sub_extra, ui.money(c["total"]), "", kind, flat=True)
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

# ------------------------------------------------------------------ transaction oversight
if _view == "tx":
    from utils import settings
    z_now = settings.z_threshold()
    out = db.alert_outcomes()
    answered = out["reviewed"] + out["dismissed"]
    rate = out["dismissed"] / answered if answered else None
    with _box("alerts", t("Are the anomaly alerts useful?"), t("'Dismiss' means the user said the alert was not a problem. If most alerts are dismissed, IPECS warns too often: raise the threshold.")):
        st.markdown(ui.kpis([(t("Waiting for the user"), out["active"], "", ""), (t("Reviewed"), out["reviewed"], "", ""),
                             (t("Dismissed"), out["dismissed"], "", ""),
                             (t("Dismiss rate"), f"{rate * 100:.0f}%" if rate is not None else "—", "", "brand")]), unsafe_allow_html=True)
        if rate is not None and answered >= 10:
            if rate > 0.5:
                st.warning(t("More than half of the alerts were dismissed. Consider raising the threshold."))
            else:
                st.success(t("Most alerts were useful to the users. The threshold can stay."))
        elif rate is not None:
            st.caption(t("Only {n} alert(s) answered so far - wait for at least 10 before changing the threshold.", n=answered))
        # the slider keeps its own value (key), loaded once from the saved setting; one Save is enough
        if "z_slider" not in st.session_state:
            st.session_state["z_slider"] = float(z_now)
        with st.form("z_form", border=False):
            z_new = st.slider(t("Anomaly threshold (|Z| above this creates an alert)"), settings.Z_MIN, settings.Z_MAX,
                              step=0.1, key="z_slider")
            rerun_check = st.checkbox(t("Re-check all users with the new threshold now"), value=True)
            if st.form_submit_button(t("Save threshold"), type="primary"):
                before = db.count_active_alerts_all()
                settings.set_z_threshold(z_new)
                z_now = settings.z_threshold()
                msg = t("Threshold saved: {z}.", z=z_now)
                if rerun_check:
                    hit = [u for u in db.list_users() if u["role"] == "user"]
                    with st.spinner(t("Checking...")):
                        for u in hit:
                            analytics.detect_anomalies(u["id"])
                    _push_users([u["id"] for u in hit])          # sent to Supabase in the background
                    msg += " " + t("Active alerts: {a} before, {b} now.", a=before, b=db.count_active_alerts_all())
                st.success(msg)

    with _box("review", t("Review transactions"), t("Find suspicious records across all users (largest |Z| or amount first) and flag them so the user checks them.")):
        users_all = [u for u in db.list_users() if u["role"] == "user"]
        f1, f2, f3, f4 = st.columns(4)
        u_sel = f1.selectbox(t("User"), [t("All")] + [u["username"] for u in users_all])
        cats = {ui.cat_label(c["category_name"]): c["id"] for c in db.get_all_categories()}
        c_sel = f2.selectbox(t("Category"), [t("All")] + list(cats.keys()), key="adm_cat_f")
        rng = f3.date_input(t("Date range"), value=(date.today() - timedelta(days=365), date.today()), key="adm_rng")
        max_amt = f4.number_input(t("Maximum amount (RM)"), min_value=0.0, value=0.0, key="adm_max")
        uid_filter = None if u_sel == t("All") else next(u["id"] for u in users_all if u["username"] == u_sel)
        s, e = (rng if isinstance(rng, (tuple, list)) and len(rng) == 2 else (None, None))
        rows = db.get_transactions(uid_filter, start=s, end=e, category_id=None if c_sel == t("All") else cats[c_sel],
                                   max_amount=max_amt if max_amt > 0 else None)
        opt_all, opt_unusual, opt_z, opt_amt = (t("All transactions"), t("Unusual only (|Z| > {z})", z=z_now),
                                                t("Highest |Z| first"), t("Largest amounts first"))
        focus = st.radio(t("Show"), [opt_all, opt_unusual, opt_z, opt_amt], horizontal=True, key="adm_focus")
        for r_ in rows:
            r_["_absz"] = abs(r_["z_score"] or 0.0)
        if focus == opt_unusual:
            rows = sorted([r_ for r_ in rows if r_["_absz"] > z_now], key=lambda r_: -r_["_absz"])
        elif focus == opt_z:
            rows = sorted(rows, key=lambda r_: -r_["_absz"])
        elif focus == opt_amt:
            rows = sorted(rows, key=lambda r_: -r_["amount"])
        alert_map = db.alert_status_map()
        st.markdown(ui.kpis([(t("Transactions shown"), len(rows), "", ""),
                             (t("Unusual (|Z| > {z})", z=z_now), sum(1 for r_ in rows if r_["_absz"] > z_now), "", ""),
                             (t("Already have an alert"), sum(1 for r_ in rows if r_["id"] in alert_map), "", "")]),
                    unsafe_allow_html=True)
        if rows:
            df = pd.DataFrame(rows)
            view = pd.DataFrame({t("User"): df["username"], t("Date"): df["date"], t("Merchant"): df["merchant"],
                                 t("Category"): df["category_name"].map(ui.cat_label), "RM": df["amount"].round(2),
                                 "Z": df["z_score"].fillna(0.0).astype(float).round(2),
                                 t("Anomaly"): df["is_anomaly"].map({1: t("Yes"), 0: ""}),
                                 t("Alert"): df["id"].map(lambda i: t(alert_map[i]) if i in alert_map else "")})
            st.dataframe(view, width="stretch", hide_index=True, height=320)
            st.download_button(t("Export CSV"), view.to_csv(index=False).encode("utf-8"), icon=":material/download:",
                               file_name="ipecs_admin_transactions.csv", mime="text/csv")
        else:
            st.markdown(ui.empty(t("No transactions match the current filters.")), unsafe_allow_html=True)
    if rows:
        with _box("flag", t("Flag a suspicious transaction")):
            flag_by_id = {r_["id"]: r_ for r_ in rows[:200]}

            def _flag_label(i):
                r_ = flag_by_id[i]
                return (f"{r_['username']} · {r_['date']} · {r_['merchant']} · {ui.cat_label(r_['category_name'])} · "
                        f"RM {r_['amount']:.2f}")

            r = flag_by_id[st.selectbox(t("Select a transaction"), list(flag_by_id.keys()), format_func=_flag_label)]
            existing = db.get_alert_for_transaction(r["id"])
            b1, b2 = st.columns(2)
            if b1.button(t("Flag for review"), type="primary", width="stretch"):
                if existing:
                    st.info(t("This transaction already has an alert."))
                else:
                    db.add_alert(r["user_id"], r["id"], r["z_score"] or 0.0)
                    _push_user_change(r["user_id"])
                    st.success(t("Alert created for the user."))
            if existing and existing["status"] == "active" and b2.button(t("Resolve alert"), width="stretch"):
                db.set_alert_status(existing["id"], r["user_id"], "reviewed")       # checked by the admin: no longer active
                _push_user_change(r["user_id"])
                st.success(t("Alert resolved."))
                st.rerun()


# ------------------------------------------------------------------ classifier & retraining
if _view == "model":
    from src import personal
    acc = db.classifier_accuracy()
    merchants, items = db.correction_examples()
    with actions:
        with st.container(horizontal=True, horizontal_alignment="right"):
            go = st.button(t("Retrain the category models"), type="primary", icon=":material/model_training:", key="adm_retrain")
    if go:
        with st.spinner(t("Retraining...")):
            res = personal.retrain_models()
        st.success(t("Retrained with {m} shop correction(s) and {i} item(s). Weighted F1 on the test split: "
                     "merchant {mf:.3f}, item {if_:.3f}.", m=res["merchant_examples"], i=res["item_examples"],
                     mf=res["merchant_f1"], if_=res["item_f1"]))
    st.markdown(ui.kpis([(t("Suggestions kept by users"), f"{acc['kept'] / acc['total'] * 100:.0f}%" if acc["total"] else "—",
                          ui._esc(t("{k} of {n}", k=acc["kept"], n=acc["total"])) if acc["total"] else "", "brand"),
                         (t("Shop corrections"), len(merchants), "", ""), (t("Saved receipt items"), len(items), "", "")]),
                unsafe_allow_html=True)
    with _box("corr", t("Most common corrections"), t("Shows how often users had to correct the suggested category. If the same correction keeps coming back, retrain so IPECS learns it for everyone.")):
        if acc["corrections"]:
            for c_ in acc["corrections"]:
                st.markdown(ui.row_html("", f"{ui.cat_label(c_['suggested'])}  →  {ui.cat_label(c_['chosen'])}",
                                        t("IPECS suggested the first, the user chose the second"), t("{n} time(s)", n=c_["times"]),
                                        flat=True), unsafe_allow_html=True)
        else:
            st.markdown(ui.empty(t("No suggestion has been corrected so far.")), unsafe_allow_html=True)
        st.caption(t("Retraining adds what users actually saved to the training data of both Naive Bayes models, so "
                     "the suggestions improve for everyone. Takes a few seconds."))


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
