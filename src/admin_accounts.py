"""Account administration and reactivation requests (Module 9, Admin Panel).

Supabase holds the master copy of every account, because users register and change their account on the phone
(hosted) version as well as on a laptop. So the admin's account list is read from Supabase, and deactivate /
reactivate / delete are written to Supabase first and then to this device. The change is seen everywhere
straight away; there is no wait for a full sync of every user's records.

When Supabase cannot be reached the same actions work on this device only and go to Supabase at the next sync.

The admin sees account details only (name, email, when created, status). No transactions, amounts or shops:
the admin manages access to the system, not the users' money."""
from datetime import datetime, timezone

from src import db_manager as db

# children before parents: a row is deleted before the row it points to
_DELETE_ORDER = ["split_payments", "bill_splits", "anomaly_alerts", "transaction_items", "forecasts", "reports",
                 "recurring_bills", "budgets", "transactions", "receipts", "categories"]
_ACCOUNT_COLS = "id,username,email,role,is_active,created_at,updated_at"


# ---------------------------------------------------------------- Supabase access (never raises)
_conn = {"at": 0.0, "ok": False}
_last_error = {}


def _client():
    """Supabase client when configured and reachable, else None. The reachability check is remembered for
    30 seconds, so one page of the Admin Panel does not test the connection again for every number.
    On the hosted server (IPECS_CLOUD) the internet test is skipped: the server is always online."""
    import time
    try:
        from src import cloud_mode, sync_manager
        if not sync_manager.is_configured():
            return None
        if cloud_mode.enabled():
            return sync_manager.get_client()
        if time.time() - _conn["at"] > 30:
            _conn.update(at=time.time(), ok=bool(sync_manager.check_connection()[0]))
        return sync_manager.get_client() if _conn["ok"] else None
    except Exception:
        return None


def forget_connection():
    """Test the connection again at the next call (e.g. after 'Test Supabase')."""
    _conn["at"] = 0.0


def _now():
    return db.now()


# ---------------------------------------------------------------- local table for requests made offline
_REQ_SQL = """CREATE TABLE IF NOT EXISTS reactivation_requests (
    id TEXT PRIMARY KEY, user_id TEXT NOT NULL, username TEXT NOT NULL, message TEXT,
    status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL, handled_at TEXT, sent INTEGER NOT NULL DEFAULT 0)"""


def _local_requests_table(c):
    c.execute(_REQ_SQL)


# ---------------------------------------------------------------- accounts
def list_accounts():
    """Every user account (no admin). Returns (accounts, source) with source 'supabase' or 'device'.
    Accounts that exist only on this device (not sent yet) are added to the Supabase list."""
    local = {u["id"]: u for u in db.list_users() if u["role"] == "user"}
    client = _client()
    if client is None:
        return sorted(local.values(), key=lambda u: u["created_at"] or ""), "device"
    try:
        remote = client.table("users").select(_ACCOUNT_COLS).neq("role", "admin").execute().data or []
    except Exception:
        return sorted(local.values(), key=lambda u: u["created_at"] or ""), "device"
    out = {u["id"]: dict(u) for u in remote}
    for uid, u in local.items():
        if uid not in out:
            out[uid] = dict(u)
    return sorted(out.values(), key=lambda u: u["created_at"] or ""), "supabase"


def _write_status(user_id, active: bool, client=None):
    """is_active on Supabase (when reachable) and on this device, with one shared updated_at so neither copy
    overwrites the other later. Returns True when Supabase was updated."""
    ts = _now()
    client = client if client is not None else _client()
    sent = False
    if client is not None:
        try:
            client.table("users").update({"is_active": int(active), "updated_at": ts}).eq("id", user_id).execute()
            sent = True
        except Exception:
            sent = False
    if db.get_user(user_id) is not None:
        if sent:                                   # already in Supabase: write locally without a pending entry
            row = dict(db.get_user(user_id))
            row.update(is_active=int(active), updated_at=ts)
            db.apply_remote_row("users", row)
            db.mark_sync_entry(user_id, "users", user_id, "synced", remote_updated_at=ts, local_updated_at=ts,
                               operation="update")
        else:                                      # direct write failed: normal local change, then the usual push
            db.update_user(user_id, is_active=int(active))
            sent = _push_user(user_id)
    return sent


def _push_user(user_id) -> bool:
    """Send this user's pending changes (here: the account row) with the normal sync. True when nothing is left."""
    try:
        from src import sync_manager
        if not sync_manager.is_configured():
            return False
        sync_manager.push_pending(user_id, {"pushed": 0, "pulled": 0, "conflicts": []})
        return not any(e["table_name"] == "users" for e in db.get_sync_entries(user_id, "pending"))
    except Exception:
        return False


def set_active(user_id, active: bool) -> bool:
    """Admin deactivates / reactivates an account. Returns True when Supabase was updated (seen everywhere now)."""
    return _write_status(user_id, active)


def deactivate_self(user_id) -> bool:
    """The user deactivates their own account (Account page). Written to Supabase straight away, so the admin
    sees it at once and the user cannot log in on another device either."""
    return _write_status(user_id, False)


def remote_status(user_id):
    """is_active of the account in Supabase (1/0), or None when Supabase cannot be asked."""
    client = _client()
    if client is None:
        return None
    try:
        rows = client.table("users").select("is_active,updated_at").eq("id", user_id).limit(1).execute().data
        return (int(rows[0]["is_active"]), rows[0]["updated_at"]) if rows else None
    except Exception:
        return None


def delete_account(user_id) -> dict:
    """Admin deletes an account for good: the account and ALL its records (transactions, receipts and their
    images, budgets, bills, splits, alerts, forecasts, reports, personal categories), in Supabase and on this
    device. Cannot be undone. Returns {"remote": bool, "local": bool, "error": text or None}."""
    out = {"remote": False, "local": False, "error": None}
    client = _client()
    if client is not None:
        try:
            from src import sync_manager
            try:                                   # receipt images in the storage bucket
                from src import image_store
                paths = [r.get("file_path") for r in
                         (client.table("receipts").select("file_path").eq("user_id", user_id).execute().data or [])]
                names = [image_store._name(p) for p in paths if p]
                if names:
                    image_store._bucket().remove([n for n in names if n])
            except Exception:
                pass
            for table in _DELETE_ORDER:
                if sync_manager._remote_ready(table):
                    client.table(table).delete().eq("user_id", user_id).execute()
            client.table("users").delete().eq("id", user_id).execute()
            try:
                client.table("reactivation_requests").delete().eq("user_id", user_id).execute()
            except Exception:
                pass
            out["remote"] = True
        except Exception as e:
            out["error"] = str(e)[:200]
            return out                             # stop: do not delete locally what is still in Supabase
    try:
        with db.get_conn() as c:
            paths = [r[0] for r in c.execute("SELECT file_path FROM receipts WHERE user_id=?", (user_id,)).fetchall()]
            for table in _DELETE_ORDER:
                c.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
            c.execute("DELETE FROM sync_log WHERE user_id=?", (user_id,))
            _local_requests_table(c)
            c.execute("DELETE FROM reactivation_requests WHERE user_id=?", (user_id,))
            c.execute("DELETE FROM users WHERE id=?", (user_id,))
        from src import receipt_manager
        for p in paths:                            # image files on this device (and the queued remote delete)
            try:
                if p:
                    receipt_manager.delete_image(p)
            except Exception:
                pass
        out["local"] = True
    except Exception as e:
        out["error"] = str(e)[:200]
    if client is None and out["local"]:
        out["error"] = "offline"                  # deleted here only; see the warning in the Admin Panel
    return out


# ---------------------------------------------------------------- reactivation requests
def request_reactivation(user_id, username, message="") -> bool:
    """A deactivated user asks the admin to reactivate the account (login page). Saved in Supabase when
    reachable (the admin sees it from any device), otherwise on this device. Returns True when saved.
    Only one open request per account."""
    msg = (message or "").strip()[:300]
    ts = _now()
    if has_open_request(user_id):
        return True
    _last_error.pop("request", None)
    client = _client()
    if client is not None:
        try:
            client.table("reactivation_requests").insert(dict(id=db.new_id(), user_id=user_id, username=username,
                                                              message=msg, status="pending", created_at=ts)).execute()
            return True
        except Exception as e:
            _last_error["request"] = str(e)[:200]  # e.g. table missing: supabase_patch_admin.sql not run
    from src import cloud_mode
    if cloud_mode.enabled():                       # hosted: the server disk is temporary, the admin would never see it
        return False
    with db.get_conn() as c:
        _local_requests_table(c)
        c.execute("INSERT INTO reactivation_requests (id, user_id, username, message, status, created_at)"
                  " VALUES (?,?,?,?,?,?)", (db.new_id(), user_id, username, msg, "pending", ts))
    return True


def has_open_request(user_id) -> bool:
    return any(r["user_id"] == user_id for r in list_requests("pending"))


def list_requests(status="pending"):
    """Requests from Supabase and from this device, newest first."""
    out = {}
    client = _client()
    if client is not None:
        try:
            for r in client.table("reactivation_requests").select("*").eq("status", status).execute().data or []:
                out[r["id"]] = dict(r, where="supabase")
        except Exception:
            pass
    with db.get_conn() as c:
        _local_requests_table(c)
        for r in c.execute("SELECT * FROM reactivation_requests WHERE status=?", (status,)).fetchall():
            out.setdefault(r["id"], dict(r, where="device"))
    return sorted(out.values(), key=lambda r: r["created_at"] or "", reverse=True)


def answer_request(req, approve: bool) -> bool:
    """Approve (the account is reactivated) or reject a request. Returns True when Supabase was updated."""
    ts = _now()
    status = "approved" if approve else "rejected"
    sent = True
    if approve:
        sent = set_active(req["user_id"], True)
    if req.get("where") == "supabase":
        client = _client()
        if client is not None:
            try:
                client.table("reactivation_requests").update({"status": status, "handled_at": ts}).eq("id", req["id"]).execute()
            except Exception:
                sent = False
    with db.get_conn() as c:
        _local_requests_table(c)
        c.execute("UPDATE reactivation_requests SET status=?, handled_at=? WHERE id=?", (status, ts, req["id"]))
    return sent
