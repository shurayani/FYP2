"""Module 1: User Account Management - register, login, logout, profile, password, deactivation."""
import streamlit as st

from src import auth, db_manager as db
from utils import pwa, ui
from utils.config import IS_MOBILE
from utils.i18n import t

user = st.session_state.get("user")

# Two states: not logged in -> login / register / admin login tabs; logged in -> profile, password, settings.
# ------------------------------------------------------------------ not logged in: login / register
if not user:
    st.markdown("<style>[data-testid='stMainBlockContainer'], .block-container { max-width: 1180px; padding-top: 1.2rem; }"
                "</style>", unsafe_allow_html=True)
    # left: what IPECS does + a small preview (hidden on a phone); right: one form at a time
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        with st.container(key="login_left"):
            st.markdown(ui.auth_panel(), unsafe_allow_html=True)
    with right:
        mode = st.session_state.get("auth_mode", "login")

        def _set_mode(m):
            st.session_state["auth_mode"] = m

        heads = {"login": (t("Welcome back"), t("Log in to see where your money went this month.")),
                 "register": (t("Create your account"), t("It takes a minute. Your data stays on your device and your own cloud.")),
                 "admin": (t("Administrator login"), t("For the system administrator only."))}
        h, sub = heads[mode]
        st.markdown(f"<div class='auth-mobile-brand'>{ui.mark_svg(size=32)}<span>IPECS</span></div>"
                    f"<div class='auth-head'><div class='t'>{h}</div><div class='s'>{sub}</div></div>",
                    unsafe_allow_html=True)
        if st.session_state.get("auth_flash"):
            st.success(st.session_state.pop("auth_flash"))

        def _logged_in(res):
            st.session_state["user"] = res
            st.session_state["_auto_synced"] = False
            st.session_state["_goto_dashboard"] = True
            st.session_state.pop("auth_mode", None)
            st.rerun()

        if mode == "login":
            with st.form("login_form", border=False):
                u = st.text_input(t("Username"), placeholder=t("Your username"))
                p = st.text_input(t("Password"), type="password", placeholder="••••••••")
                ok = st.form_submit_button(t("Log in"), type="primary", width="stretch")
            if ok:
                res, msg, deact = auth.login_ex(u, p)
                st.session_state["deact"] = deact          # right password, deactivated account
                if res and res["role"] == "admin":
                    st.error(t("This is an administrator account. Use Administrator login below."))
                elif res:
                    _logged_in(res)
                elif not deact:
                    st.error(t(msg))
            deact = st.session_state.get("deact")
            if deact:                                       # the way to reach the admin: a reactivation request
                from src import admin_accounts
                with st.container(key="card_deact"):
                    st.markdown(ui.row_html("", t("Account deactivated"),
                                            t("{u} cannot log in until the administrator reactivates it.", u=deact["username"]),
                                            "", "", ui.pill(t("Deactivated"), "grey"), flat=True), unsafe_allow_html=True)
                    if admin_accounts.has_open_request(deact["id"]):
                        st.info(t("Your request has been sent. Try logging in again after the administrator approves it."))
                    else:
                        note = st.text_area(t("Message to the administrator (optional)"), max_chars=300,
                                            placeholder=t("e.g. I deactivated it by mistake."), key="deact_note")
                        if st.button(t("Request reactivation"), type="primary", width="stretch", key="deact_req"):
                            if admin_accounts.request_reactivation(deact["id"], deact["username"], note):
                                st.rerun()
                            st.error(t("The request could not be sent to the administrator. Please try again later."))
            with st.container(horizontal=True, vertical_alignment="center", key="auth_q1"):
                st.markdown(f"<span class='auth-q'>{t('New to IPECS?')}</span>", unsafe_allow_html=True)
                st.button(t("Create an account"), on_click=_set_mode, args=("register",), type="tertiary", key="to_register")
        elif mode == "register":
            with st.form("register_form", border=False):
                ru = st.text_input(t("Username"), key="reg_user")
                re_ = st.text_input(t("Email"), key="reg_email")
                c1, c2 = st.columns(2)
                rp = c1.text_input(t("Password"), type="password", key="reg_pw")
                rc = c2.text_input(t("Confirm password"), type="password", key="reg_pw2")
                sub_ok = st.form_submit_button(t("Create account"), type="primary", width="stretch")
            if sub_ok:
                ok, msg = auth.register(ru, re_, rp, rc)
                if ok:
                    st.session_state["auth_mode"] = "login"
                    st.session_state["auth_flash"] = t(msg)
                    st.rerun()
                st.error(t(msg))
            with st.container(horizontal=True, vertical_alignment="center", key="auth_q2"):
                st.markdown(f"<span class='auth-q'>{t('Already have an account?')}</span>", unsafe_allow_html=True)
                st.button(t("Log in"), on_click=_set_mode, args=("login",), type="tertiary", key="to_login")
        else:
            if IS_MOBILE:                                   # admin work is done on the laptop (full version) only
                st.info(t("The Admin Panel is only available on the laptop version of IPECS."))
            else:
                with st.form("admin_login_form", border=False):
                    au = st.text_input(t("Username"), key="adm_user")
                    ap = st.text_input(t("Password"), type="password", key="adm_pw")
                    aok = st.form_submit_button(t("Log in as administrator"), type="primary", width="stretch")
                if aok:
                    res, msg = auth.login(au, ap)
                    if res and res["role"] == "admin":
                        _logged_in(res)
                    elif res:
                        st.error(t("This account is not an administrator."))
                    else:
                        st.error(t(msg))
            st.button(t("Back to user login"), on_click=_set_mode, args=("login",), type="tertiary", key="to_login2")
        st.write("")
        pwa.install_box()                     # 'Install IPECS app' button
        if mode != "admin" and not IS_MOBILE:       # no admin on the phone version
            st.button(t("Administrator login"), on_click=_set_mode, args=("admin",), type="tertiary", key="to_admin",
                      icon=":material/admin_panel_settings:")
    st.stop()

# ------------------------------------------------------------------ logged in
fresh = db.get_user(user["id"])
ui.page_header(t("Account"), t("Your profile, password and settings."), ratio=None)
st.write("")
left, right = st.columns([1, 2.3], gap="large")
with left:
    with st.container(key="card_profile"):
        n_tx = len(db.get_transactions(user["id"])) if user["role"] != "admin" else 0
        n_rc = len(db.get_receipts(user["id"])) if user["role"] != "admin" else 0
        n_cat = len([c for c in db.get_categories(user["id"]) if not c["is_system"]]) if user["role"] != "admin" else 0
        stats = ("" if user["role"] == "admin" else
                 f"<div class='pf-stats'><div><b>{n_tx}</b><span>{t('Transactions')}</span></div>"
                 f"<div><b>{n_rc}</b><span>{t('Receipts')}</span></div><div><b>{n_cat}</b><span>{t('Own categories')}</span></div></div>")
        st.markdown(f"<div class='pf'><div class='pf-cover'></div><div class='pf-avatar'>{ui._esc(fresh['username'][:1].upper())}</div>"
                    f"<div class='pf-name'>{ui._esc(fresh['username'])}</div><div class='pf-mail'>{ui._esc(fresh['email'])}</div>"
                    f"<div style='margin:.5rem 0 .2rem'>{ui.pill(t(fresh['role'].title()), 'green')}</div>"
                    f"<div class='pf-since'>{ui._esc(t('Member since'))} {ui._esc(ui.local_time(fresh['created_at'], False))}</div>"
                    f"{stats}</div>", unsafe_allow_html=True)
with right:
    _view = ui.view_switcher("acc_view", {"profile": t("Profile"), "password": t("Password"),
                                           "settings": t("Settings")}, "profile")

    if _view == "profile":
        with st.container(key="card_pdetails"):
            st.markdown(ui.sec(t("Personal details")), unsafe_allow_html=True)
            with st.form("profile_form", border=False):
                c1, c2 = st.columns(2)
                new_name = c1.text_input(t("Username"), value=fresh["username"])
                new_email = c2.text_input(t("Email"), value=fresh["email"])
                save = st.form_submit_button(t("Save changes"), type="primary")
            if save:
                ok, msg = auth.update_profile(user["id"], new_name, new_email)
                if ok:
                    st.session_state["user"].update(username=new_name.strip(), email=new_email.strip().lower())
                    st.success(t(msg))
                    st.rerun()
                else:
                    st.error(t(msg))

    if _view == "password":
        with st.container(key="card_pw"):
            st.markdown(ui.sec(t("Change password")), unsafe_allow_html=True)
            if user["role"] == "admin":
                st.caption(t("The administrator password is configured through the ADMIN_PASSWORD setting, but you can also change it here."))
            else:
                st.caption(t("Use at least 6 characters. You stay logged in on this device."))
            with st.form("pw_form", border=False):
                cur = st.text_input(t("Current password"), type="password")
                c1, c2 = st.columns(2)
                new = c1.text_input(t("New password"), type="password")
                conf = c2.text_input(t("Confirm new password"), type="password")
                go = st.form_submit_button(t("Change password"), type="primary")
            if go:
                ok, msg = auth.change_password(user["id"], cur, new, conf)
                (st.success if ok else st.error)(t(msg))

    if _view == "settings":
        with st.container(key="card_prefs"):
            st.markdown(ui.sec(t("Preferences")), unsafe_allow_html=True)
            st.markdown(ui.row_html("", t("Language"), t("Use the EN / BM switch at the top right."),
                                    "English" if st.session_state.get("lang") != "ms" else "Bahasa Melayu", flat=True)
                        + ui.row_html("", t("Appearance"), t("Light, dark or follow the device: app menu (⋮) → Settings."), "", flat=True),
                        unsafe_allow_html=True)
        if user["role"] != "admin":
            with st.container(key="card_data"):
                st.markdown(ui.sec(t("Your data")), unsafe_allow_html=True)
                st.markdown(ui.row_html("", t("Export"), t("Download your transactions as CSV from the Transactions page."), "", flat=True),
                            unsafe_allow_html=True)
            with st.container(key="card_danger"):
                st.markdown(ui.sec(t("Deactivate account")), unsafe_allow_html=True)
                st.caption(t("Deactivating your account stops you from logging in on every device. To come back, log in and press Request reactivation; the administrator approves it."))
                confirm = st.checkbox(t("I understand and want to deactivate my account"))
                if st.button(t("Deactivate my account"), disabled=not confirm):
                    auth.deactivate_account(user["id"])
                    lang = st.session_state.get("lang", "en")
                    st.session_state.clear()
                    st.session_state["lang"] = lang
                    st.rerun()
        if st.button(t("Log out"), key="logout_account", icon=":material/logout:"):
            lang = st.session_state.get("lang", "en")
            st.session_state.clear()
            st.session_state["lang"] = lang
            st.rerun()
