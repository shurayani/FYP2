"""Small shared Streamlit helpers (login guard, formatting, sidebar, auto-sync)."""
import time
from datetime import date, datetime, timezone

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from src import db_manager as db
from utils.i18n import t


def current_user():
    return st.session_state.get("user")


def require_login(admin_only: bool = False):
    """Redirect un-authenticated visitors to the login screen; enforce the admin role (NFR09)."""
    user = current_user()
    if not user:
        st.warning(t("Please log in to continue."))
        st.page_link("views/1_Account.py", label=t("Go to login"))
        st.stop()
    if admin_only and user.get("role") != "admin":
        st.error(t("Access denied. This page is only available to the administrator."))
        st.stop()
    return user


def money(x) -> str:
    """12.5 -> 'RM 12.50' ; 1234 -> 'RM 1,234.00'"""
    try:
        return f"RM {float(x):,.2f}"
    except (TypeError, ValueError):
        return "RM 0.00"


def cat_label(name: str) -> str:
    """Translate the seven system category names; custom names are shown as typed."""
    return t(name)


def category_map(user_id):
    """{display label: category_id} for the user's selectable categories (a dict: label -> id in one step)."""
    return {cat_label(c["category_name"]): c["id"] for c in db.get_categories(user_id)}


def new_category_box(user_id, key):
    """'+ New category' button next to a category choice (receipts, transactions), so a missing category can be
    created on the spot, also on the mobile version where the Categories page is not shown. Renaming and deleting
    stay on the Categories page (laptop)."""
    box = st.popover(t("+ New category")) if hasattr(st, "popover") else st.expander(t("+ New category"))
    with box:
        name = st.text_input(t("New category name"), key=f"newcat_{key}")
        if st.button(t("Create category"), key=f"newcat_btn_{key}"):
            if len((name or "").strip()) < 2:
                st.error(t("Please enter a category name."))
            elif db.category_name_taken(name, user_id):
                st.error(t("A category with that name already exists."))
            else:
                db.add_category(name, user_id)
                st.session_state.pop(f"newcat_{key}", None)
                if hasattr(st, "toast"):
                    st.toast(t("Category created."))
                st.rerun()


def progress_bar(pct: float, colour: str) -> str:
    return f"<div class='bar'><i style='width:{max(0, min(100, pct)):.0f}%;background:{colour}'></i></div>"


def online_status(max_age: int = 30) -> bool:
    """Connectivity check cached for a short time so every rerun does not block on the network."""
    from src.ocr_module import is_online
    last = st.session_state.get("_online_checked", 0)
    if time.time() - last > max_age or "_online" not in st.session_state:
        st.session_state["_online"] = is_online(1.5)
        st.session_state["_online_checked"] = time.time()
    return st.session_state["_online"]


HOME_PAGE = None          # set by app.py on every run: the default (Dashboard / login) page


def logout(extra_keep=()):
    """Log out and go to the main address. Without the switch the browser stays on e.g. /Account, a page the
    logged-out app does not have: Streamlit then shows "Page not found" over the login form, which also
    blocks the Enter key, and after the next login the user lands on that old page instead of the Dashboard."""
    keep = {k: st.session_state.get(k) for k in ("lang", "lang_choice", "_lang_prev", *extra_keep)
            if k in st.session_state}
    st.session_state.clear()
    st.session_state.update(keep)
    if HOME_PAGE is not None:
        st.switch_page(HOME_PAGE)
    st.rerun()


SYNC_PUSH_EVERY = 20       # seconds: send new changes to Supabase at most this often
SYNC_FULL_EVERY = 300      # seconds: also fetch changes made on other devices (e.g. the phone) this often


def run_auto_sync(user_id, force=False):
    """Synchronisation is a background feature of the system, not a module with its own page (FR16/FR17):
    at login a full sync; afterwards new changes are sent within SYNC_PUSH_EVERY seconds and changes from the
    other devices are fetched every SYNC_FULL_EVERY seconds, whenever the laptop is online. Offline, changes
    wait (pending) and go out by themselves when the connection is back. Never raises."""
    from src import sync_manager
    if not sync_manager.is_configured() or not online_status():
        return
    now_ = time.time()
    try:
        if force or not st.session_state.get("_auto_synced") or \
                now_ - st.session_state.get("_last_full_sync", 0) > SYNC_FULL_EVERY:
            st.session_state["_auto_synced"] = True
            st.session_state["_last_full_sync"] = st.session_state["_last_push"] = now_
            st.session_state["last_sync_result"] = sync_manager.sync_now(user_id)
        elif now_ - st.session_state.get("_last_push", 0) > SYNC_PUSH_EVERY:
            st.session_state["_last_push"] = now_
            from src import db_manager as db
            if db.sync_counts(user_id)["pending"]:
                sync_manager.push_pending(user_id, {"pushed": 0, "pulled": 0, "conflicts": []})
    except Exception:
        pass                                   # stays pending; tried again on the next page change


def month_options(n_back: int = 12, n_forward: int = 1):
    from src import analytics
    cur = analytics.month_str(date.today())
    return [analytics.add_months(cur, i) for i in range(n_forward, -n_back - 1, -1)]


def page_header(title: str, subtitle: str = "", ratio=(3, 2)):
    """Every page starts the same way: title and one short line on the left, actions on the right.
    Returns the right-hand column for the page's main buttons."""
    if ratio is None:                                   # no actions: the subtitle can use the full width
        left, right = st.container(), None
    else:
        left, right = st.columns(list(ratio), vertical_alignment="bottom")
    left.markdown(f"<div class='ph-title'>{_esc(title)}</div>"
                  + (f"<div class='ph-sub'>{_esc(subtitle)}</div>" if subtitle else ""), unsafe_allow_html=True)
    return right


# ---------------------------------------------------------------- bank-style amount input
_MONEY_DIR = Path(__file__).resolve().parent.parent / "components" / "money_input"
_money_component = (components.declare_component("money_input", path=str(_MONEY_DIR))
                    if (_MONEY_DIR / "index.html").exists() else None)
_THEME_DIR = Path(__file__).resolve().parent.parent / "components" / "theme_sync"
_theme_component = (components.declare_component("theme_sync", path=str(_THEME_DIR))
                    if (_THEME_DIR / "index.html").exists() else None)


def theme_sync():
    """Invisible helper: marks the page as light or dark so assets/ipecs.css uses the right colours."""
    if _theme_component is not None:
        _theme_component(key="theme_sync", default=None)


def money_input(label, value=0.0, key=None, disabled=False):
    """Amount input that works like a bank app: starts at 0.00 and each digit pushes the value up from the sen
    (1 -> 0.01, 12 -> 0.12, 125 -> 1.25). Returns a float in RM with 2 decimals.
    The value is sent to Python when you press Enter or leave the field.
    `value` is only the STARTING amount (use a new `key` to start over). Falls back to st.number_input
    if the component folder is missing."""
    value = round(float(value or 0.0), 2)
    # falls back to Streamlit's normal number box when the components folder is missing
    if _money_component is None:
        return float(st.number_input(label, min_value=0.0, value=value, step=0.10, format="%.2f", key=key))
    out = _money_component(label=label, value=value, disabled=disabled, key=key, default=value)
    try:
        return round(max(float(out), 0.0), 2)
    except (TypeError, ValueError):
        return value


def local_time(ts, with_time=True):
    """UTC ISO timestamp (as stored in the database) -> this computer's local time, e.g. '19 Oct 2026, 5:43 PM'."""
    if not ts:
        return "—"
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt = dt.astimezone()
        day = f"{dt.day} {dt:%b %Y}"
        return f"{day}, {dt.hour % 12 or 12}:{dt:%M} {dt:%p}" if with_time else day
    except (ValueError, TypeError):
        return str(ts)


def budget_banner(user_id):
    """Red banner for categories over this month's budget (>= 100 %), amber for >= 75 %."""
    from src import analytics
    bva = analytics.budget_vs_actual(user_id, analytics.month_str(date.today()))
    if bva.empty:
        return

    def lines(df):
        return "; ".join(f"{cat_label(r['category_name'])} (RM {r['actual']:,.2f} / RM {r['budget']:,.2f})"
                         for _, r in df.iterrows())

    over = bva[bva["pct"] >= 100]
    near = bva[(bva["pct"] >= 75) & (bva["pct"] < 100)]
    if not over.empty:
        st.error(t("Over budget this month: {items}", items=lines(over)))
    if not near.empty:
        st.warning(t("Close to the budget limit (75% or more): {items}", items=lines(near)))



def budget_gate(user_id, parts, txn_date, key) -> bool:
    """Confirmation gate before saving. parts = [(category_id, amount)].
    Within budget (or no budget set) -> True at once. If the save would push a category over its monthly budget,
    the FIRST press only explains what would happen and returns False; pressing save again with the same
    values returns True (the user has seen the warning and chose to continue)."""
    from src import analytics
    store = f"_gate_{key}"
    over = analytics.overspend_check(user_id, parts, txn_date)
    if not over:
        st.session_state.pop(store, None)
        return True
    signature = repr((sorted((str(c), round(float(a), 2)) for c, a in parts), str(txn_date)))
    if st.session_state.get(store) == signature:
        st.session_state.pop(store, None)
        return True
    st.session_state[store] = signature
    items = "; ".join(f"{cat_label(o['category_name'])}: RM {o['before']:,.2f} → RM {o['after']:,.2f} "
                      f"({t('budget')} RM {o['budget']:,.2f})" for o in over)
    st.warning(t("This will take you over budget: {items}. Change the amount or category, or press the save "
                 "button again to save anyway.", items=items))
    return False


# ---------------------------------------------------------------- look & feel
from html import escape as _esc

CHART_COLORS = ["#0B6B4F", "#E0A100", "#C2410C", "#2F6FA8", "#6D5BB0", "#5E9F3E", "#8A8F98", "#B5466B"]
try:                                                    # one chart style everywhere (Plotly)
    import plotly.express as _px
    import plotly.graph_objects as _go
    import plotly.io as _pio
    _pio.templates["ipecs"] = _go.layout.Template(layout=dict(
        font=dict(family="Inter, sans-serif", size=13), colorway=CHART_COLORS,   # text colour comes from the theme
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(gridcolor="rgba(128,128,128,0.18)", linecolor="rgba(128,128,128,0.35)", zeroline=False),
        yaxis=dict(gridcolor="rgba(128,128,128,0.18)", linecolor="rgba(128,128,128,0.35)", zeroline=False),
        legend=dict(bgcolor="rgba(0,0,0,0)"), margin=dict(t=30, b=10, l=10, r=10)))
    _px.defaults.template = "ipecs"    # no plotly_white: its dark text would vanish in the dark theme
    _px.defaults.color_discrete_sequence = CHART_COLORS
except Exception:
    pass

_MONTHS_MS = ["Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos", "September", "Oktober",
              "November", "Disember"]


def month_label(month: str) -> str:
    """'2026-10' -> 'October 2026' (or 'Oktober 2026' in BM)."""
    try:
        y, m = month.split("-")
        m = int(m)
    except (ValueError, AttributeError):
        return str(month)
    name = _MONTHS_MS[m - 1] if st.session_state.get("lang") == "ms" else date(2000, m, 1).strftime("%B")
    return f"{name} {y}"


def mark_svg(bg="#0B6B4F", size=48, ink="#FFFFFF") -> str:
    """The IPECS mark: a receipt with a torn edge."""
    return (f"<svg width='{size}' height='{size}' viewBox='0 0 48 48' xmlns='http://www.w3.org/2000/svg' "
            f"aria-hidden='true'><rect width='48' height='48' rx='12' fill='{bg}'/>"
            f"<path d='M15 10h18v27l-3-2.5-3 2.5-3-2.5-3 2.5-3-2.5-3 2.5z' fill='{ink}'/>"
            "<path d='M19 16.5h10M19 21h7M19 25.5h10' stroke='#F5C451' stroke-width='2.2' "
            "stroke-linecap='round'/></svg>")


def sidebar_brand() -> str:
    return f"<div class='side-brand'>{mark_svg('#0B6B4F', 30)}<span>IPECS</span></div>"


def brand_header() -> str:
    return ("<div class='brand'>" + mark_svg() +
            "<div><div class='brand-name'>IPECS</div>"
            f"<div class='brand-tag'>{_esc(t('Integrated Personal Expense Categorization System'))}</div></div></div>"
            f"<p class='brand-pitch'>{_esc(t('Snap a receipt and IPECS sorts your spending into categories, tracks your budgets and warns you about unusual expenses.'))}</p>")


def receipt_slip(month_text, lines, total, top_category=None) -> str:
    """This month's spending printed like a receipt. lines = [(category label, amount)]."""
    rows = "".join(f"<div class='slip-line'><span class='slip-item'>{_esc(name)}</span><span class='slip-dots'></span>"
                   f"<span class='slip-amt'>{money(amount)}</span></div>" for name, amount in lines)
    if not rows:
        rows = f"<div class='slip-empty'>{_esc(t('No spending recorded yet this month.'))}</div>"
    foot = (f"<div class='slip-foot'>{_esc(t('Most frequent category: {c}', c=top_category))}</div>"
            if top_category else "")
    return ("<div class='slip-wrap'><div class='slip'>"
            f"<div class='slip-head'><span class='slip-brand'>IPECS</span><span>{_esc(month_text)}</span></div>"
            f"<div class='slip-sub'>{_esc(t('Spending so far this month'))}</div><div class='slip-rule'></div>"
            f"{rows}<div class='slip-rule'></div>"
            f"<div class='slip-total'><span>{_esc(t('Total'))}</span><span>{money(total)}</span></div>{foot}"
            "</div></div>")


def budget_meter(pct) -> str:
    """Budget used this month as a bar: teal, orange from 75 %, red from 100 %."""
    if pct is None:
        return (f"<div class='meter'><div class='meter-top'><span>{_esc(t('Budget used this month'))}</span>"
                f"<b>—</b></div><div class='meter-note'>{_esc(t('No budgets set for this month.'))}</div></div>")
    colour = "#C2410C" if pct >= 100 else "#D08A00" if pct >= 75 else "#0B6B4F"
    return (f"<div class='meter'><div class='meter-top'><span>{_esc(t('Budget used this month'))}</span>"
            f"<b>{pct:.0f}%</b></div><div class='meter-track'>"
            f"<div class='meter-fill' style='width:{max(0, min(100, pct)):.0f}%;background:{colour}'></div></div></div>")



def bill_reminders(user_id, key_prefix="dash"):
    """Recurring bills that are due: Add / Change amount / Skip. Nothing happens automatically."""
    from src import analytics, recurring
    due = recurring.due_bills(user_id)
    if not due:
        return
    st.markdown(f"<div class='sec'>{_esc(t('Bills due'))}</div>", unsafe_allow_html=True)
    for b in due:
        when = (t("overdue since {d}", d=f"{b['due'].day} {b['due']:%b}") if b["overdue"]
                else t("due {d}", d=f"{b['due'].day} {b['due']:%b}"))
        with st.container(key=f"{key_prefix}_bill_{b['id']}"):
            c1, c2, c3, c4 = st.columns([3.2, 0.8, 1.3, 0.8], vertical_alignment="center")
            c1.markdown(row_html(badge(b["category_name"]), b["name"], cat_label(b["category_name"]), money(b["amount"]), "",
                                 pill(when, "red" if b["overdue"] else "amber")), unsafe_allow_html=True)
            if c2.button(t("Add"), key=f"{key_prefix}_add_{b['id']}", type="primary"):
                recurring.confirm(b, user_id)
                analytics.detect_anomalies(user_id)
                st.rerun()
            with c3.popover(t("Change amount")):
                new_amt = money_input(t("This month's amount"), value=float(b["amount"]),
                                      key=f"{key_prefix}_amt_{b['id']}")
                keep = st.checkbox(t("Use this amount from now on"), key=f"{key_prefix}_keep_{b['id']}")
                if st.button(t("Add with this amount"), key=f"{key_prefix}_addamt_{b['id']}") and new_amt > 0:
                    recurring.confirm(b, user_id, amount=new_amt, keep_amount=keep)
                    analytics.detect_anomalies(user_id)
                    st.rerun()
            if c4.button(t("Skip"), key=f"{key_prefix}_skip_{b['id']}"):
                recurring.skip(b, user_id)
                st.rerun()



def view_switcher(key, options: dict, default):
    """Row of section buttons that replaces st.tabs and REMEMBERS the chosen section when the language or
    dark mode changes. options = {section id: label}; returns the chosen section id."""
    store = f"_view_{key}"
    current = st.session_state.get(store, default)
    if current not in options:
        current = default
    widget_key = f"{key}_{st.session_state.get('lang', 'en')}"      # new labels = new widget, same choice

    def _changed():
        chosen = st.session_state.get(widget_key)
        if chosen is None:                                         # clicking the active section again
            st.session_state[widget_key] = st.session_state.get(store, default)
        else:
            st.session_state[store] = chosen

    extra = {} if widget_key in st.session_state else {"default": current}   # avoids Streamlit's double-value warning
    st.segmented_control("section", list(options.keys()), format_func=lambda k: options[k],
                         key=widget_key, on_change=_changed, label_visibility="collapsed", **extra)
    st.session_state[store] = current
    return current


_DAYS_MS = ["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu", "Ahad"]


def full_date(d) -> str:
    """date -> 'Tuesday, 8 December 2026' (or 'Selasa, 8 Disember 2026')."""
    if st.session_state.get("lang") == "ms":
        return f"{_DAYS_MS[d.weekday()]}, {d.day} {_MONTHS_MS[d.month - 1]} {d.year}"
    return f"{d:%A}, {d.day} {d:%B %Y}"


def go_scan():
    """'Scan a receipt' opens Receipts -> Scan receipt."""
    st.session_state["_view_rc_view"] = "ocr"
    st.session_state[f"rc_view_{st.session_state.get('lang', 'en')}"] = "ocr"
    st.switch_page("views/2_Receipts.py")


def go_manual_entry():
    """'Add expense' everywhere opens the one entry form: Receipts -> Manual entry."""
    st.session_state["_view_rc_view"] = "manual"
    st.session_state[f"rc_view_{st.session_state.get('lang', 'en')}"] = "manual"
    st.switch_page("views/2_Receipts.py")


def local_date(d) -> str:
    """date -> '22 Nov 2026' (English) or '22 November 2026' (Bahasa Melayu)."""
    if st.session_state.get("lang") == "ms":
        return f"{d.day} {_MONTHS_MS[d.month - 1]} {d.year}"
    return f"{d.day} {d.strftime('%b %Y')}"



# ---------------------------------------------------------------- v4 "ledger" look: login panel + dashboard blocks
def login_panel() -> str:
    """Left half of the login page: green panel with the pitch and a small printed receipt."""
    pts = [t("Reads your receipts with Gemini AI"), t("Tells you how much is safe to spend each day"),
           t("Warns you when a spending looks unusual")]
    lines = "".join(f"<div class='lp-pt'><span>{i:02d}</span>{_esc(p)}</div>" for i, p in enumerate(pts, 1))
    return ("<div class='login-panel'>"
            f"<div class='lp-brand'>IPECS<small>{_esc(t('EXPENSE TRACKER FOR STUDENTS'))}</small></div>"
            f"<div class='lp-title'>{_esc(t('Snap the receipt.'))}<br>{_esc(t('We will do the bookkeeping.'))}</div>"
            f"<p class='lp-text'>{_esc(t('Every item on your receipt goes into the right category, and your budget tells you how much you can still spend today.'))}</p>"
            f"{lines}"
            "<div class='lp-slip'><b>MYDIN MALL</b><div class='lp-dim'>04/10/2026</div>"
            "<div class='lp-ln'><span>MILO 1KG</span><span>17.90</span></div><div class='lp-tag'>Groceries</div>"
            "<div class='lp-ln'><span>PANADOL 10S</span><span>2.50</span></div><div class='lp-tag'>Health</div>"
            "<div class='lp-ln lp-tot'><b>TOTAL</b><b>20.40</b></div></div></div>")


def hero_total(total, budget_total, pct, top_cat) -> str:
    """'SPENT THIS MONTH  RM 319.83' with the overall budget bar underneath."""
    if budget_total:
        bar = (f"<div class='lg-bar'><i style='width:{max(0, min(100, pct)):.0f}%;"
               f"background:{'#C2410C' if pct >= 100 else '#D08A00' if pct >= 75 else '#0B6B4F'}'></i></div>")
        note = t("{p:.0f}% of your {b} budget", p=pct, b=money(budget_total))
    else:
        bar, note = "", t("No monthly budget set yet.")
    if top_cat:
        note += " · " + t("{c} is where you spend most often", c=top_cat)
    return (f"<div class='lg-hero'><div class='lg-label'>{_esc(t('SPENT THIS MONTH'))}</div>"
            f"<div class='lg-big'>{money(total)}</div>{bar}<div class='lg-note'>{_esc(note)}</div></div>")


def safe_card(safe_per_day, days_left, month_end_text, has_budget) -> str:
    """Dark green card: how much can be spent today so every budget lasts until the end of the month."""
    if not has_budget:
        return (f"<div class='lg-safe'><div class='lg-label'>{_esc(t('SAFE TO SPEND TODAY'))}</div>"
                f"<div class='lg-safe-big'>—</div><div class='lg-safe-note'>"
                f"{_esc(t('Set a monthly budget to see how much you can spend each day.'))}</div></div>")
    note = (t("Stay under this every day and all your budgets last until {d} ({n} day(s) left).",
              d=month_end_text, n=days_left) if safe_per_day > 0.005 else
            t("This month's budgets are used up. Anything you spend now goes over budget until {d}.", d=month_end_text))
    return (f"<div class='lg-safe'><div class='lg-label'>{_esc(t('SAFE TO SPEND TODAY'))}</div>"
            f"<div class='lg-safe-big'>{money(safe_per_day)}</div><div class='lg-safe-note'>{_esc(note)}</div></div>")


def budget_rows(pace) -> str:
    """One line per budget: name, bar, spent / budget, plus a pace warning under the list."""
    if pace is None or pace.empty:
        return f"<div class='lg-empty'>{_esc(t('No monthly budgets yet.'))}</div>"
    rows, warns = [], []
    for _, b in pace.sort_values("pct", ascending=False).iterrows():
        col = "#C2410C" if b["pct"] >= 100 else "#D08A00" if b["pct"] >= 75 else "#0B6B4F"
        cls = " lg-over" if b["pct"] >= 100 else ""
        rows.append(f"<div class='lg-row'><span class='lg-n'><span class='lg-dot' style='background:{cat_colour(b['category_name'])}'></span>"
                    f"{_esc(cat_label(b['category_name']))}</span>"
                    f"<span class='lg-b'><span class='lg-bar'><i style='width:{min(100, b['pct']):.0f}%;background:{col}'></i></span></span>"
                    f"<span class='lg-v{cls}'>{b['actual']:,.2f} / {b['budget']:,.0f}</span></div>")
        if b.get("over_on") not in (None, "now") and not (isinstance(b.get("over_on"), float)):
            warns.append(t("At this pace {c} passes its budget on {d}.", c=cat_label(b["category_name"]),
                           d=local_date(b["over_on"])))
    w = "".join(f"<div class='lg-warn'>{_esc(x)}</div>" for x in warns[:2])
    return "".join(rows) + w


def section_label(text) -> str:
    return f"<div class='lg-sec'>{_esc(text)}</div>"



def cat_colour(name) -> str:
    """The same colour for a category everywhere (budget rows, charts)."""
    base = ["Food and Beverage", "Groceries", "Transport", "Utilities", "Education", "Health", "Entertainment", "Shopping"]
    i = base.index(name) if name in base else sum(map(ord, str(name)))
    return CHART_COLORS[i % len(CHART_COLORS)]


def dashboard_banner(total, budget_total, pct, top_cat, safe_per_day, days_left, month_end_text) -> str:
    """Laptop dashboard: one green banner with the month's spending (left) and the safe amount for today (right)."""
    if budget_total:
        fill = "#F5C451" if pct < 100 else "#E7896A"
        bar = f"<div class='lb-bar'><i style='width:{max(0, min(100, pct)):.0f}%;background:{fill}'></i></div>"
        note = t("{p:.0f}% of your {b} budget", p=pct, b=money(budget_total))
        safe = money(safe_per_day)
        safe_note = (t("Stay under this every day and all your budgets last until {d} ({n} day(s) left).",
                       d=month_end_text, n=days_left) if safe_per_day > 0.005 else
                     t("This month's budgets are used up. Anything you spend now goes over budget until {d}.",
                       d=month_end_text))
    else:
        bar, note, safe = "", t("No monthly budget set yet."), "—"
        safe_note = t("Set a monthly budget to see how much you can spend each day.")
    if top_cat:
        note += " · " + t("{c} is where you spend most often", c=top_cat)
    return ("<div class='lg-banner'><div class='lb-left'>"
            f"<div class='lb-label'>{_esc(t('SPENT THIS MONTH'))}</div><div class='lb-big'>{money(total)}</div>{bar}"
            f"<div class='lb-note'>{_esc(note)}</div></div><div class='lb-right'>"
            f"<div class='lb-label'>{_esc(t('SAFE TO SPEND TODAY'))}</div><div class='lb-safe'>{safe}</div>"
            f"<div class='lb-note'>{_esc(safe_note)}</div></div></div>")


def forecast_rows(forecasts, limit=4) -> str:
    """Next month's forecast as short lines: category, amount and the 80 % range."""
    if not forecasts:
        return ""
    out = []
    for f in sorted(forecasts, key=lambda x: -x["forecast_amount"])[:limit]:
        out.append(f"<div class='lg-row'><span class='lg-n'><span class='lg-dot' style='background:{cat_colour(f['category_name'])}'></span>"
                   f"{_esc(cat_label(f['category_name']))}</span><span class='lg-b lg-dim'>"
                   f"{(f.get('confidence_lower') or 0):,.0f}–{(f.get('confidence_upper') or 0):,.0f}</span>"
                   f"<span class='lg-v'>{money(f['forecast_amount'])}</span></div>")
    return "".join(out)



# ---------------------------------------------------------------- v5 building blocks (one look on every page)
def kpis(items) -> str:
    """Row of number tiles. items = [(label, value, note, tone)], tone '' or 'brand'. Two per row on a phone."""
    out = []
    for it in items:
        label, value, note, tone = (list(it) + ["", ""])[:4]
        txt = isinstance(value, str) and not any(value.startswith(x) for x in ("RM", "−", "-", "—")) and not value[:1].isdigit()
        out.append(f"<div class='kpi {tone}'><div class='kpi-l'>{_esc(label)}</div>"
                   f"<div class='kpi-v{' txt' if txt else ''}'>{_esc(str(value))}</div>"
                   + (f"<div class='kpi-n'>{note}</div>" if note else "") + "</div>")
    return "<div class='kpis'>" + "".join(out) + "</div>"


def sec(text) -> str:
    return f"<div class='sec'>{_esc(text)}</div>"


def pill(text, tone="grey") -> str:
    return f"<span class='pill {tone}'>{_esc(text)}</span>"


def badge(category_name, letter=None) -> str:
    """Rounded square in the category colour with its first letter."""
    letter = (letter or cat_label(category_name) or "?").strip()[:1].upper()
    return f"<span class='tx-badge' style='background:{cat_colour(category_name)}'>{_esc(letter)}</span>"


def row_html(lead, title, sub="", right="", right_sub="", pills="", flat=False) -> str:
    """One list row: lead (badge), title + small line under it, amount on the right. Values are escaped by the caller
    where they come from the user (title / sub are escaped here)."""
    return (f"<div class='tx-row{' flat' if flat else ''}'>{lead}<div class='tx-main'><div class='tx-m'>{_esc(title)}</div>"
            f"<div class='tx-sub'>{_esc(sub)}{pills}</div></div>"
            f"<div class='tx-amt'>{_esc(right)}" + (f"<small>{_esc(right_sub)}</small>" if right_sub else "") + "</div></div>")


def clickable_row(key, html) -> bool:
    """A list row that opens something when the whole row is clicked (an invisible button covers it)."""
    with st.container(key=f"row_{key}"):
        st.markdown(html, unsafe_allow_html=True)
        return st.button(t("Open"), key=f"rowbtn_{key}")


def link_tile(key, html, page, state=None):
    """A card (tile, banner) that opens another page when clicked anywhere; state = session values to set first
    (e.g. which section of that page to show)."""
    with st.container(key=f"row_{key}"):
        st.markdown(html, unsafe_allow_html=True)
        if st.button(t("Open"), key=f"rowbtn_{key}"):
            for k, v in (state or {}).items():
                st.session_state[k] = v
            st.switch_page(page)


def empty(title, text="") -> str:
    return f"<div class='empty'><b>{_esc(title)}</b>{_esc(text)}</div>"


def tone_colour(pct) -> str:
    return "#C2410C" if pct >= 100 else "#D08A00" if pct >= 75 else "#0B6B4F"


def auth_panel() -> str:
    """Left half of the login page: the promise, three short points, and a picture of IPECS at work
    (a receipt being read, the item it put in a category, the amount that is safe to spend today)."""
    def ic(path):
        return (f"<svg width='26' height='26' viewBox='0 0 24 24' fill='none' stroke='#F5C451' stroke-width='2' "
                f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>{path}</svg>")
    feats = [(ic("<path d='M4 4h16v16l-3-2-3 2-3-2-3 2-3-2-1 2z'/><path d='M8 9h8M8 13h5'/>"), t("Scan a receipt, every item is sorted for you")),
             (ic("<circle cx='12' cy='12' r='9'/><path d='M12 7v5l3 2'/>"), t("See how much is safe to spend today")),
             (ic("<path d='M12 3l9 16H3z'/><path d='M12 10v4M12 17h.01'/>"), t("Get warned about unusual spending"))]
    feat_html = "".join(f"<div class='auth-feat'>{i}<span>{_esc(x)}</span></div>" for i, x in feats)
    head = _esc(t("Know where every ringgit goes.")).replace(_esc(t("ringgit")), f"<em>{_esc(t('ringgit'))}</em>", 1)
    receipt = ("<div class='art-receipt'><b>MYDIN MALL</b><div class='d'>04/12/2026 18:42</div>"
               "<div class='l'><span>MILO 1KG</span><span>17.90</span></div><div class='c' style='color:#0B6B4F'>Groceries</div>"
               "<div class='l'><span>PANADOL 10S</span><span>2.50</span></div><div class='c' style='color:#5E9F3E'>Health</div>"
               "<div class='l'><span>NASI LEMAK</span><span>4.50</span></div><div class='c' style='color:#B7791F'>Food and Beverage</div>"
               "<div class='l tot'><span>TOTAL</span><span>24.90</span></div></div>")
    cards = (f"<div class='art-card art-a'><span class='ok'>✓</span><div><div class='k'>{_esc(t('Sorted'))}</div>"
             f"<div><b>{_esc(cat_label('Groceries'))}</b> · RM 17.90</div></div></div>"
             f"<div class='art-card art-c'><span class='warn'>!</span><div><div class='k'>{_esc(t('Unusual'))}</div>"
             f"<div><b>RM 86.00</b> · {_esc(cat_label('Shopping'))}</div></div></div>"
             f"<div class='art-card art-b'><div class='k'>{_esc(t('Safe to spend today'))}</div><div class='v'>RM 15.07</div>"
             f"<div class='mini'><span>{_esc(cat_label('Food and Beverage'))}</span><b>62%</b></div>"
             f"<div class='bar'><i style='width:62%;background:#E0A100'></i></div>"
             f"<div class='mini'><span>{_esc(cat_label('Groceries'))}</span><b>40%</b></div>"
             f"<div class='bar'><i style='width:40%'></i></div></div>")
    return ("<div class='auth-panel'><div class='auth-copy'>"
            f"<div class='auth-brand'>{mark_svg('#FFFFFF', 30, ink='#0B6B4F')}<span>IPECS</span></div>"
            f"<div class='auth-eyebrow'><i></i>{_esc(t('Smart expense tracking for students'))}</div>"
            f"<div class='auth-title'>{head}</div>"
            f"<p class='auth-text'>{_esc(t('Scan receipts, set budgets and see your spending clearly, even offline.'))}</p>"
            f"<div class='auth-feats'>{feat_html}</div>"
            f"<div class='auth-trust'>{_esc(t('Works offline · English and Bahasa Melayu · Your data stays yours'))}</div></div>"
            f"<div class='auth-art'>{receipt}{cards}</div></div>")


# ---------------------------------------------------------------- mobile version (phone app layout)
MOBILE_CSS = """
/* one narrow column, room at the bottom for the menu bar; page headers smaller, no long subtitles */
[data-testid="stMainBlockContainer"], .block-container { max-width:600px !important; padding:0.6rem 0.9rem 6.5rem !important; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display:none !important; }
.ph-title { font-size:1.45rem; } .ph-sub { display:none; }
/* the page title is enough on a phone; its action buttons sit in one row under it */

/* bottom menu bar */
/* the side padding keeps the bar clear of the small badges Streamlit Cloud shows in the bottom corner,
   and keeps the round Scan button in the middle of the screen */
.st-key-mnav { position:fixed !important; left:0; right:0; bottom:0; z-index:999990; height:76px; padding:6px 58px 14px;
  background:var(--surface); border-top:1px solid var(--line); box-shadow:0 -6px 18px rgba(16,24,40,.06);
  display:flex !important; flex-wrap:nowrap !important; justify-content:space-around; align-items:center; gap:0 !important; }
.st-key-mnav > div { flex:1 1 0 !important; width:auto !important; min-width:0 !important; }
[class*="st-key-mnav_"] [data-testid="stPageLink-NavLink"] { flex-direction:column; gap:2px; padding:4px 0; background:transparent !important;
  border:0; justify-content:center; }
[class*="st-key-mnav_"] [data-testid="stPageLink-NavLink"] p { font-size:0.62rem !important; font-weight:600; color:var(--muted);
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:100%; }
[class*="st-key-mnav_"] [data-testid="stIconMaterial"] { font-size:1.45rem; color:var(--muted); }
[class*="st-key-mnav_"][class*="_on"]:not([class*="mnav_scan"]) p, [class*="st-key-mnav_"][class*="_on"]:not([class*="mnav_scan"]) [data-testid="stIconMaterial"] { color:var(--brand) !important; }
/* the round Scan button in the middle */
[class*="st-key-mnav_scan"] { display:flex; justify-content:center; }
[class*="st-key-mnav_scan"] button { width:60px !important; height:60px !important; min-height:0 !important; border-radius:50% !important;
  margin-top:-30px; background:var(--brand) !important; color:#fff !important; border:4px solid var(--page) !important;
  box-shadow:0 10px 22px rgba(11,107,79,.4); padding:0 !important; flex-direction:column; font-size:0 !important; }
/* only the icon shows inside the circle: hide the label so the icon sits in the exact centre */
[class*="st-key-mnav_scan"] button, [class*="st-key-mnav_scan"] button > div { display:flex !important; align-items:center !important;
  justify-content:center !important; gap:0 !important; }
[class*="st-key-mnav_scan"] button > div { width:100%; height:100%; margin:0 !important; padding:0 !important; }
[class*="st-key-mnav_scan"] button [data-testid="stMarkdownContainer"], [class*="st-key-mnav_scan"] button p { display:none !important; }
[class*="st-key-mnav_scan"] button span:has([data-testid="stIconMaterial"]), [class*="st-key-mnav_scan"] button [data-testid="stIconMaterial"] {
  margin:0 !important; padding:0 !important; line-height:1 !important; }
.st-key-mnav [class*="st-key-mnav_scan"] button [data-testid="stIconMaterial"] { font-size:1.7rem !important; color:#fff !important; }
[class*="st-key-mnav_scan"] button:hover, [class*="st-key-mnav_scan"] button:focus, [class*="st-key-mnav_scan"] button:active {
  background:var(--brand) !important; color:#fff !important; border-color:var(--page) !important; }
/* on the Receipts page the circle gets a ring so you can see you are there */
[class*="st-key-mnav_scan_on"] button { box-shadow:0 0 0 3px var(--brand-soft), 0 10px 22px rgba(11,107,79,.4) !important; }

/* language switch on the left: on Streamlit Cloud the right side of the top bar has its own buttons */
.st-key-langbar { left:10px !important; right:auto !important; }
/* home */
.m-top { display:flex; justify-content:space-between; align-items:center; margin:0.2rem 0 0.8rem; }
.m-date { font-size:0.8rem; color:var(--muted); }
.m-hello { font-size:1.3rem; font-weight:700; letter-spacing:-0.02em; }
.m-av { width:38px; height:38px; border-radius:50%; background:var(--brand); color:#fff; font-weight:700; display:flex;
  align-items:center; justify-content:center; }
.m-hero { display:block; border-radius:18px; padding:1rem 1.1rem 0.9rem; margin:0;
  background:radial-gradient(300px 120px at 100% -20%, rgba(255,255,255,.18), transparent 60%), linear-gradient(150deg,#0E7A5A,#0B6B4F 50%,#05402F); }
.m-hero .h-big { font-size:2rem; margin:0.1rem 0 0.5rem; }
.m-hrow { display:flex; justify-content:space-between; margin-top:0.6rem; font-size:0.76rem; color:rgba(255,255,255,.85); }
.m-hrow b { display:block; font-size:1.02rem; color:#fff; margin-top:1px; }
.m-hnote { margin-top:0.45rem; font-size:0.7rem; color:rgba(255,255,255,.7); }
/* 4 shortcuts in one row: HTML tiles (icon above, name under), each covered by an invisible button */
.st-key-m_quick { display:grid !important; grid-template-columns:repeat(4, minmax(0, 1fr)) !important; gap:0 !important;
  margin:0.5rem 0 0.2rem; padding:0.7rem 0.25rem 0.55rem; background:var(--surface); border:1px solid var(--line); border-radius:18px; }
.st-key-m_quick > div { width:100% !important; min-width:0 !important; }
.qa { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:6px; width:100%; padding:2px 0; }
.qa-ic { width:46px; height:46px; border-radius:15px; background:var(--brand-soft); color:var(--brand);
  display:flex; align-items:center; justify-content:center; }
.qa-ic svg { width:22px; height:22px; }
.qa-lb { font-size:0.72rem; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:100%; text-align:center; }
[class*="st-key-row_qa_"]:active .qa-ic { transform:scale(.94); }
.m-note { font-size:0.72rem; color:var(--muted); text-align:center; margin:0.35rem 0 0.2rem; }
[class*="st-key-card_m_"] { padding:0.3rem 0.9rem !important; border-radius:16px !important; }

/* details open as a sheet from the bottom of the screen */
@media (max-width: 700px) {
  div[role="dialog"] { margin:auto 0 0 0 !important; width:100% !important; max-width:100% !important; max-height:90vh;
    border-radius:22px 22px 0 0 !important; overflow-y:auto; }
}
"""
