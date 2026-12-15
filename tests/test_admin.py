"""Admin rework (Dec 2026): accounts read/written in Supabase, reactivation requests, delete, counts-only
statistics, and the retraining check (before/after on a fixed test set). Supabase is an in-memory fake."""
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import admin_accounts, admin_stats, auth, db_manager as db, retrain, sync_manager  # noqa: E402


class Q:
    def __init__(self, store, name):
        self.store, self.name, self.f, self.lim, self.op, self.row, self.cnt = store, name, [], None, "sel", None, False

    def select(self, *_, count=None): self.cnt = bool(count); return self
    def eq(self, k, v): self.f.append(lambda r, k=k, v=v: r.get(k) == v); return self
    def neq(self, k, v): self.f.append(lambda r, k=k, v=v: r.get(k) != v); return self
    def gte(self, k, v): self.f.append(lambda r, k=k, v=v: (r.get(k) or "") >= v); return self
    def ilike(self, k, v): self.f.append(lambda r, k=k, v=v: str(r.get(k, "")).lower() == v.lower()); return self
    def limit(self, n): self.lim = n; return self
    def range(self, a, b): self.rng = (a, b); return self
    def upsert(self, row): self.op, self.row = "up", row; return self
    def insert(self, row): self.op, self.row = "up", row; return self
    def update(self, row): self.op, self.row = "upd", row; return self
    def delete(self): self.op = "del"; return self

    def execute(self):
        tbl = self.store.setdefault(self.name, {})
        hit = [k for k, r in tbl.items() if all(f(r) for f in self.f)]
        if self.op == "up":
            key = self.row.get("id") or self.row.get("key")
            tbl[key] = {**tbl.get(key, {}), **self.row}
            return type("R", (), {"data": [tbl[key]], "count": None})
        if self.op == "upd":
            for k in hit:
                tbl[k].update(self.row)
            return type("R", (), {"data": [tbl[k] for k in hit], "count": None})
        if self.op == "del":
            for k in hit:
                del tbl[k]
            return type("R", (), {"data": [], "count": None})
        rows = [tbl[k] for k in hit]
        if hasattr(self, "rng"):
            rows = rows[self.rng[0]: self.rng[1] + 1]
        return type("R", (), {"data": rows[: self.lim] if self.lim else rows, "count": len(hit)})


class Fake:
    def __init__(self): self.store = {}
    def table(self, name): return Q(self.store, name)


def _setup(online=True):
    db.DB_PATH = Path(tempfile.mkdtemp()) / "test.db"
    auth.init()
    fake = Fake()
    sync_manager.get_client = lambda: fake
    sync_manager.is_configured = lambda: online
    sync_manager.check_connection = (lambda: (True, "ok")) if online else (lambda: (False, "offline"))
    sync_manager._remote_ready = lambda table: True
    admin_accounts.forget_connection()
    return fake


def _user(name):
    auth.register(name, f"{name}@x.com", "secret1", "secret1")
    return auth.login(name, "secret1")[0]["id"]


def test_deactivate_seen_everywhere_and_request():
    fake = _setup()
    uid = _user("dina")
    sync_manager.sync_now(uid)                                   # account is in Supabase
    # the user deactivates on the phone -> Supabase is updated at once (no wait for a sync)
    auth.deactivate_account(uid)
    assert fake.store["users"][uid]["is_active"] == 0
    users, src = admin_accounts.list_accounts()
    assert src == "supabase" and [u for u in users if u["id"] == uid][0]["is_active"] == 0
    # login: right password but deactivated -> offered a reactivation request
    user, msg, deact = auth.login_ex("dina", "secret1")
    assert user is None and deact["id"] == uid
    admin_accounts.request_reactivation(uid, "dina", "by mistake")
    reqs = admin_accounts.list_requests("pending")
    assert len(reqs) == 1 and reqs[0]["message"] == "by mistake" and admin_accounts.has_open_request(uid)
    admin_accounts.request_reactivation(uid, "dina")             # only one open request
    assert len(admin_accounts.list_requests("pending")) == 1
    assert admin_accounts.answer_request(reqs[0], True)
    assert fake.store["users"][uid]["is_active"] == 1 and not admin_accounts.list_requests("pending")
    assert auth.login("dina", "secret1")[0] is not None


def test_admin_deactivation_reaches_other_device():
    """The admin deactivates in Supabase; this device still says active -> login follows Supabase."""
    fake = _setup()
    uid = _user("eli")
    sync_manager.sync_now(uid)
    fake.store["users"][uid].update(is_active=0, updated_at="2999-01-01T00:00:00.000+00:00")
    assert auth.login("eli", "secret1")[0] is None
    assert db.get_user(uid)["is_active"] == 0


def test_offline_status_change_and_request():
    _setup(online=False)
    uid = _user("fay")
    assert admin_accounts.set_active(uid, False) is False         # offline: this device only
    assert db.get_user(uid)["is_active"] == 0
    assert any(e["table_name"] == "users" for e in db.get_sync_entries(uid, "pending"))
    admin_accounts.request_reactivation(uid, "fay")
    assert admin_accounts.list_requests("pending")[0]["where"] == "device"


def test_delete_account_everywhere():
    fake = _setup()
    uid, other = _user("gus"), _user("hana")
    food = db.category_uuid("Food and Beverage")
    tx = db.add_transaction(uid, "KFC", date.today(), 12.0, food)
    db.add_split(uid, tx, "Aina", 5)
    db.add_transaction(other, "Tealive", date.today(), 8.0, food)
    sync_manager.sync_now(uid); sync_manager.sync_now(other)
    res = admin_accounts.delete_account(uid)
    assert res["remote"] and res["local"] and not res["error"]
    assert uid not in fake.store["users"] and not any(r["user_id"] == uid for r in fake.store["transactions"].values())
    assert db.get_user(uid) is None and db.get_transactions(uid) == []
    assert len(db.get_transactions(other)) == 1                  # nobody else is touched


def test_stats_have_no_personal_data():
    _setup(online=False)
    uid = _user("ivy")
    food = db.category_uuid("Food and Beverage")
    db.add_transaction(uid, "KFC", date.today(), 12.0, food, predicted_category_id=food)
    db.add_transaction(uid, "Shell", date.today(), 50.0, food, predicted_category_id=db.category_uuid("Transport"))
    tx_m, _ = admin_stats.usage_by_month(6)
    assert sum(tx_m.values()) == 2
    acc = admin_stats.suggestion_accuracy()
    assert acc["total"] == 2 and acc["kept"] == 1
    merchants, _ = admin_stats.training_examples()
    assert merchants == [{"text": "Shell", "category": "Food and Beverage"}] and set(merchants[0]) == {"text", "category"}


def test_retrain_check_is_real():
    """'before' and 'after' are scored on the same fixed rows; user examples actually change the model."""
    a = retrain.evaluate("merchant", [])
    b = retrain.evaluate("merchant", [])
    assert a["f1_before"] == b["f1_before"] and a["test_rows"] > 0 and not a["accepted"]
    # 30 user corrections teaching a made-up shop name -> learned on the held-out user examples
    ex = [{"text": f"zzqshop branch {i}", "category": "Health"} for i in range(30)]
    r = retrain.evaluate("merchant", ex)
    assert r["user_test_rows"] == 6 and r["user_after"] == 1.0 and r["user_after"] > r["user_before"]
    assert r["accepted"]
