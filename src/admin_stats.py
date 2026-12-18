"""Numbers the administrator needs to run the system - counts only, never whose money or how much.

Every function reads Supabase when it can be reached (it has the records of every device, phone and laptop) and
this device's database otherwise. Only the columns a number needs are read: dates for activity, status for
alerts, category ids for suggestion accuracy. The admin never receives amounts, dates of purchases or usernames
next to records.

The one exception is retraining (training_examples): it needs the TEXT that was categorised (shop name or item
name) and the category the user chose - without the user, the amount or the date."""
from collections import Counter
from datetime import date, timedelta

from src import db_manager as db

PAGE = 1000


def _client():
    """Supabase client when reachable (shares the 30-second connection check of admin_accounts)."""
    from src import admin_accounts
    return admin_accounts._client()


def _select(client, table, cols, since=None, since_col="created_at", eq=None):
    """All rows of one table (only the given columns), page by page."""
    out, start = [], 0
    while True:
        q = client.table(table).select(cols)
        if since:
            q = q.gte(since_col, since)
        for k, v in (eq or {}).items():
            q = q.eq(k, v)
        rows = q.range(start, start + PAGE - 1).execute().data or []
        out.extend(rows)
        if len(rows) < PAGE:
            return out
        start += PAGE


def source() -> str:
    """'Supabase (all devices)' or 'this device only' - shown under the numbers."""
    return "supabase" if _client() is not None else "device"


def usage_by_month(months=6):
    """({'YYYY-MM': transactions added}, {'YYYY-MM': receipts scanned}) - when records were ADDED (created_at)."""
    client = _client()
    first = (date.today().replace(day=1) - timedelta(days=31 * (months - 1))).replace(day=1).isoformat()
    if client is not None:
        try:
            tx = Counter(r["created_at"][:7] for r in _select(client, "transactions", "created_at", first, eq={"is_deleted": 0}))
            rc = Counter(r["created_at"][:7] for r in _select(client, "receipts", "created_at", first, eq={"is_deleted": 0}))
            return dict(tx), dict(rc)
        except Exception:
            pass
    with db.get_conn() as c:
        tx = {r[0]: r[1] for r in c.execute("SELECT substr(created_at,1,7), COUNT(*) FROM transactions"
                                            " WHERE is_deleted=0 AND created_at >= ? GROUP BY 1", (first,))}
        rc = {r[0]: r[1] for r in c.execute("SELECT substr(created_at,1,7), COUNT(*) FROM receipts"
                                            " WHERE is_deleted=0 AND created_at >= ? GROUP BY 1", (first,))}
    return tx, rc


def scans_per_day(days=30):
    """{'YYYY-MM-DD': receipts read by Gemini} (UTC days) - to compare with the daily Gemini quota."""
    since = (date.today() - timedelta(days=days)).isoformat()
    client = _client()
    if client is not None:
        try:
            return dict(Counter(r["created_at"][:10] for r in _select(client, "receipts", "created_at", since)))
        except Exception:
            pass
    with db.get_conn() as c:
        return {r[0]: r[1] for r in c.execute("SELECT substr(created_at,1,10), COUNT(*) FROM receipts"
                                              " WHERE created_at >= ? GROUP BY 1", (since,))}


def alert_outcomes():
    """How users answered anomaly alerts, all users together: {'active', 'reviewed', 'dismissed'}.
    Tells the admin whether the anomaly threshold is set well (many dismissed = too sensitive)."""
    out = {"active": 0, "reviewed": 0, "dismissed": 0}
    client = _client()
    if client is not None:
        try:
            for r in _select(client, "anomaly_alerts", "status,is_deleted"):
                if r["status"] != "active" or not r["is_deleted"]:
                    out[r["status"]] = out.get(r["status"], 0) + 1
            return out
        except Exception:
            pass
    return db.alert_outcomes()


def _system_names(client=None):
    """{category id: name} of the standard categories (the same ids on every device)."""
    names = {c["id"]: c["category_name"] for c in db.get_all_categories() if c.get("is_system")}
    if client is not None:
        try:
            for c in _select(client, "categories", "id,category_name", eq={"is_system": 1, "is_deleted": 0}):
                names[c["id"]] = c["category_name"]
        except Exception:
            pass
    return names


def suggestion_accuracy():
    """How often users kept the category IPECS suggested: {'total', 'kept', 'corrections': [...]}.
    Uses two category ids per record; nothing else."""
    client = _client()
    if client is not None:
        try:
            names = _system_names(client)
            rows = [r for r in _select(client, "transactions", "category_id,predicted_category_id", eq={"is_deleted": 0})
                    if r.get("predicted_category_id")]
            kept = sum(1 for r in rows if r["category_id"] == r["predicted_category_id"])
            pairs = Counter((names.get(r["predicted_category_id"]), names.get(r["category_id"]))
                            for r in rows if r["category_id"] != r["predicted_category_id"])
            top = [{"suggested": a, "chosen": b, "times": n} for (a, b), n in pairs.most_common()
                   if a and b][:5]
            return {"total": len(rows), "kept": kept, "corrections": top}
        except Exception:
            pass
    return db.classifier_accuracy()


def training_examples():
    """(merchants, items) for retraining: [{'text', 'category'}] - the shop/item name and the standard category
    the user chose. Shops only where the user CHANGED the suggestion (that is what the model got wrong)."""
    client = _client()
    if client is not None:
        try:
            names = _system_names(client)
            merchants = [{"text": r["merchant"], "category": names[r["category_id"]]}
                         for r in _select(client, "transactions", "merchant,category_id,predicted_category_id",
                                          eq={"is_deleted": 0})
                         if r.get("predicted_category_id") and r["category_id"] != r["predicted_category_id"]
                         and r["category_id"] in names]
            try:
                rows = _select(client, "transaction_items", "item_name,note,category_id", eq={"is_deleted": 0})
            except Exception:                         # Supabase without the note column yet
                rows = _select(client, "transaction_items", "item_name,category_id", eq={"is_deleted": 0})
            items = [{"text": f"{r['item_name']} {r.get('note') or ''}".strip(), "category": names[r["category_id"]]}
                     for r in rows if r["category_id"] in names]
            return merchants, items
        except Exception:
            pass
    return db.correction_examples()


# ---------------------------------------------------------------- health checks (real requests, timed)
def gemini_test() -> dict:
    """Send one real request to Gemini and time it. {'ok', 'model', 'seconds', 'reply', 'error'}."""
    import time
    from utils import gemini_helper
    from utils.config import GEMINI_MODEL
    out = {"ok": False, "model": GEMINI_MODEL, "seconds": None, "reply": "", "error": None}
    if not gemini_helper.is_configured():
        out["error"] = "GEMINI_API_KEY is not set"
        return out
    t0 = time.time()
    try:
        out["reply"] = (gemini_helper._call([{"text": "Reply with the single word OK."}], timeout=15) or "").strip()[:60]
        out["ok"] = True
        out["model"] = gemini_helper.LAST_MODEL_USED   # the model that actually answered (may be a reserve)
    except Exception as e:
        out["error"] = str(e)[:200]
    out["seconds"] = round(time.time() - t0, 2)
    return out


def supabase_test() -> dict:
    """Read one row AND write + read back one row in Supabase, timed.
    {'ok', 'read_ms', 'write_ms', 'accounts', 'error'}. The written row is app_settings 'health_check'."""
    import time
    out = {"ok": False, "read_ms": None, "write_ms": None, "accounts": None, "error": None}
    try:
        from src import sync_manager
        ok, msg = sync_manager.check_connection()
        if not ok:
            out["error"] = msg
            return out
        client = sync_manager.get_client()
        t0 = time.time()
        res = client.table("users").select("id", count="exact").neq("role", "admin").limit(1).execute()
        out["read_ms"] = round((time.time() - t0) * 1000)
        out["accounts"] = res.count
        stamp = db.now()
        t0 = time.time()
        client.table("app_settings").upsert({"key": "health_check", "value": stamp, "updated_at": stamp}).execute()
        back = client.table("app_settings").select("value").eq("key", "health_check").limit(1).execute().data
        out["write_ms"] = round((time.time() - t0) * 1000)
        if not back or back[0]["value"] != stamp:
            out["error"] = "the test value written was not read back"
            return out
        out["ok"] = True
    except Exception as e:
        msg = str(e)
        if "app_settings" in msg:
            msg = "table app_settings is missing - run supabase_patch_admin.sql. " + msg
        out["error"] = msg[:220]
    return out
