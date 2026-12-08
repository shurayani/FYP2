"""Run with:  python -m pytest -q   (or  python tests/test_core.py)
Covers the logic the report evaluates: parsing, classifier, Z-score rule, budgets, reports, forecasts,
offline change tracking and last-write-wins sync (against an in-memory fake Supabase)."""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import analytics, auth, classifier, db_manager as db, forecast, preprocessor, sync_manager  # noqa: E402


def fresh_db():
    db.DB_PATH = Path(tempfile.mkdtemp()) / "test.db"
    auth.init()


def test_parser():
    text = "TESCO EXTRA\nTel 03-1234\nDate: 05/09/2026 14:22\nSUBTOTAL 40.00\nJUMLAH  RM 42.50\nCASH 50.00"
    f = preprocessor.parse_fields(text)
    assert f["merchant"] == "TESCO EXTRA" and f["amount"] == 42.50 and f["date"] == date(2026, 9, 5)
    assert preprocessor.parse_date("3 Oct 2026") == date(2026, 10, 3)
    v = preprocessor.validate_structured({"merchant": "KFC", "date": "2026-08-01", "amount": "RM 12.90"})
    assert v["amount"] == 12.9 and v["complete"]


def test_classifier():
    assert classifier.predict_category_name("KFC Damansara") == "Food and Beverage"
    assert classifier.predict_category_name("Petronas Penampang") == "Transport"
    assert classifier.predict_category_name("Guardian Pharmacy") == "Health"


def test_auth_and_isolation():
    fresh_db()
    assert auth.login("admin", "admin123")[0]["role"] == "admin"
    ok, _ = auth.register("alice", "alice@x.com", "secret1", "secret1")
    assert ok
    assert not auth.register("alice", "other@x.com", "secret1", "secret1")[0]
    u, _ = auth.login("alice", "secret1")
    assert u and u["role"] == "user"
    assert auth.login("alice", "wrong")[0] is None
    auth.deactivate_account(u["id"])
    assert auth.login("alice", "secret1")[0] is None
    assert len(db.get_categories(u["id"])) == len(db.SYSTEM_CATEGORIES)


def test_zscore_budget_report_forecast():
    fresh_db()
    auth.register("bob", "bob@x.com", "secret1", "secret1")
    uid = auth.login("bob", "secret1")[0]["id"]
    food = db.category_uuid("Food and Beverage")
    today = date.today()
    for i in range(1, 200):
        db.add_transaction(uid, "KFC", today - timedelta(days=i), 10 + (i % 5), food)
    big = db.add_transaction(uid, "KFC", today, 200.0, food)
    res = analytics.detect_anomalies(uid)
    assert res["flagged"] >= 1
    alert = db.get_alert_for_transaction(big)
    assert alert and abs(alert["z_score"]) > 2.0
    # Z-score of a flat category is 0 -> never flagged
    m = analytics.month_str(today)
    db.upsert_budget(uid, food, m, 300)
    bva = analytics.budget_vs_actual(uid, m)
    assert len(bva) == 1 and bva.iloc[0]["actual"] > 0
    rep = analytics.build_report(uid, m)
    assert rep["total"] > 0 and rep["categories"][0]["budget"] == 300
    db.save_report(uid, m, rep)
    db.save_report(uid, m, rep)                     # regenerate keeps one report
    assert len(db.get_reports(uid)) == 1
    out = forecast.generate_forecasts(uid)
    assert out["saved"] == 1
    f = db.get_forecasts(uid, forecast.target_month())[0]
    assert f["confidence_lower"] <= f["forecast_amount"] <= f["confidence_upper"]
    # soft delete + pending sync log
    db.delete_transaction(big, uid)
    assert big not in [t["id"] for t in db.get_transactions(uid)]
    assert db.sync_counts(uid)["pending"] > 0


def test_split_bills():
    """A shared bill: budgets/reports/Z-scores use the user's share; settling does not change it."""
    fresh_db()
    auth.register("cara", "cara@x.com", "secret1", "secret1")
    uid = auth.login("cara", "secret1")[0]["id"]
    auth.register("dan", "dan@x.com", "secret1", "secret1")
    other = auth.login("dan", "secret1")[0]["id"]
    food = db.category_uuid("Food and Beverage")
    today = date.today()
    m = analytics.month_str(today)
    tx = db.add_transaction(uid, "Steamboat", today, 60.0, food)
    a = db.add_split(uid, tx, "Aina", 20)
    db.add_split(uid, tx, " mira ", 20)
    assert db.split_total(tx) == 40.0
    row = [r for r in db.get_transactions(uid) if r["id"] == tx][0]
    assert row["amount"] == 60.0 and row["others_share"] == 40.0          # paid stays, share is computed
    assert float(analytics.monthly_summary(uid, m)["total"].sum()) == 20.0
    df = analytics.transactions_df(uid)
    assert float(df.loc[df["id"] == tx, "paid"].iloc[0]) == 60.0
    db.add_payment(uid, a, 5, today, "cash")                             # part payment
    s_a = [s for s in db.get_splits(uid) if s["id"] == a][0]
    assert s_a["paid"] == 5 and s_a["remaining"] == 15 and not s_a["is_settled"]
    db.add_payment(uid, a, 15, today)                                    # rest -> settled, share unchanged
    assert [s for s in db.get_splits(uid) if s["id"] == a][0]["is_settled"] == 1
    assert float(analytics.monthly_summary(uid, m)["total"].sum()) == 20.0
    assert [s["person_name"] for s in db.get_splits(uid, settled=False)] == ["mira"]
    tx2 = db.add_transaction(uid, "Mixue", today, 30.0, food)            # Mira owes on two bills
    b2 = db.add_split(uid, tx2, "Mira", 15)
    used = db.pay_person(uid, "MIRA", 30)                                # owes 20 + 15; oldest bill first
    left = db.get_splits(uid, settled=False)
    assert sum(x[1] for x in used) == 30 and [s["id"] for s in left] == [b2] and left[0]["remaining"] == 5
    assert len(db.get_payments(uid)) == 4
    db.delete_payment(db.get_payments(uid, b2)[0]["id"], uid)            # undo a payment -> owed again
    assert [s["remaining"] for s in db.get_splits(uid, settled=False)] == [15]
    assert db.settle_person(uid, "mira") == 1 and not db.get_splits(uid, settled=False)
    assert db.split_people(uid) and db.get_splits(other) == []          # private to the user
    assert db.sync_counts(uid)["pending"] > 0                            # splits take part in sync
    db.delete_transaction(tx, uid)                                       # splits + payments go with it
    assert all(s["transaction_id"] != tx for s in db.get_splits(uid)) and db.split_total(tx) == 0.0
    assert all(p["merchant"] != "Steamboat" for p in db.get_payments(uid))


def test_split_by_item():
    """Combo shared by four + one person's drink + 5 % tax: shares add up exactly to the bill."""
    from src.split_math import allocate_by_item
    people = ["Me", "Aina", "Bo", "Cy"]
    total, subs = allocate_by_item([(40, people), (6, ["Aina"])], people, 48.30)
    assert total == {"Me": 10.5, "Aina": 16.8, "Bo": 10.5, "Cy": 10.5} and subs["Aina"] == 16.0
    total, _ = allocate_by_item([(10, ["Me", "Aina", "Bo"])], people, 10.0)      # RM 10 / 3 -> 3.34 + 3.33 + 3.33
    assert round(sum(total.values()), 2) == 10.0 and total["Cy"] == 0 and sorted(total.values())[-1] == 3.34


def test_similar_shop_and_bill_forecast():
    """'sewa' gets the category of 'sewa rumah'; an active recurring bill sets the floor of next month's forecast."""
    from src import personal
    fresh_db()
    auth.register("gina", "gina@x.com", "secret1", "secret1")
    uid = auth.login("gina", "secret1")[0]["id"]
    db.add_category("Rent", uid)
    rent = [c for c in db.get_categories(uid) if c["category_name"] == "Rent"][0]["id"]
    db.add_transaction(uid, "sewa rumah", date.today(), 230.0, rent)
    assert personal.merchant_memory(uid, "Sewa")["id"] == rent
    assert personal.merchant_memory(uid, "KFC") is None
    db.add_bill(uid, "sewa rumah", 230.0, rent, 7)
    res = forecast.generate_forecasts(uid)
    f = [x for x in db.get_forecasts(uid, res["target"]) if x["category_id"] == rent][0]
    assert f["forecast_amount"] == 230.0 and res["from_bills"] == [("Rent", 230.0)]


class FakeTable:
    def __init__(self, store, name):
        self.store, self.name, self.f, self.lim = store, name, [], None

    def select(self, *_): return self
    def eq(self, k, v): self.f.append((k, v)); return self
    def limit(self, n): self.lim = n; return self
    def upsert(self, row): self.row = row; self._op = "up"; return self

    def execute(self):
        tbl = self.store.setdefault(self.name, {})
        if getattr(self, "_op", None) == "up":
            tbl[self.row["id"]] = dict(self.row)
            return type("R", (), {"data": [self.row]})
        rows = [r for r in tbl.values() if all(r.get(k) == v for k, v in self.f)]
        return type("R", (), {"data": rows[: self.lim] if self.lim else rows})


class FakeClient:
    def __init__(self): self.store = {}
    def table(self, name): return FakeTable(self.store, name)


def test_sync_lww():
    fresh_db()
    auth.register("cara", "cara@x.com", "secret1", "secret1")
    uid = auth.login("cara", "secret1")[0]["id"]
    fake = FakeClient()
    sync_manager.get_client = lambda: fake
    sync_manager.is_configured = lambda: True
    sync_manager.check_connection = lambda: (True, "ok")
    food = db.category_uuid("Food and Beverage")
    tid = db.add_transaction(uid, "Old Town", date.today(), 12.0, food)
    assert db.sync_counts(uid)["pending"] >= 2             # user + transaction logged offline
    r = sync_manager.sync_now(uid)
    assert r["ok"] and db.sync_counts(uid)["pending"] == 0 and tid in fake.store["transactions"]
    # edit on both sides -> conflict, later updated_at wins
    db.update_transaction(tid, uid, merchant="Local Edit")
    remote = dict(fake.store["transactions"][tid]); remote["merchant"] = "Remote Edit"
    remote["updated_at"] = "2999-01-01T00:00:00.000+00:00"
    fake.store["transactions"][tid] = remote
    r = sync_manager.sync_now(uid)
    assert len(r["conflicts"]) == 1 and r["conflicts"][0]["kept"] == "remote"
    assert db.get_transaction(tid)["merchant"] == "Remote Edit"
    st = sync_manager.status(uid)
    assert st["conflict_count"] == 1 and st["conflicts"][0]["kept"] == "remote"
    # offline delete reaches the server as soft-delete
    db.delete_transaction(tid, uid)
    sync_manager.sync_now(uid)
    assert fake.store["transactions"][tid]["is_deleted"] == 1
    # remote-only record is pulled
    rid = "11111111-1111-1111-1111-111111111111"
    fake.store.setdefault("budgets", {})[rid] = dict(id=rid, user_id=uid, category_id=food, budget_month="2026-10",
        budget_amount=99.0, created_at="2026-10-01T00:00:00.000+00:00", updated_at="2026-10-02T00:00:00.000+00:00", is_deleted=0)
    r = sync_manager.sync_now(uid)
    assert r["pulled"] >= 1 and db.get_row("budgets", rid)["budget_amount"] == 99.0


def test_split_sync():
    """Split bills reach Supabase, and a split made on the phone is pulled to the laptop."""
    fresh_db()
    auth.register("fia", "fia@x.com", "secret1", "secret1")
    uid = auth.login("fia", "secret1")[0]["id"]
    fake = FakeClient()
    sync_manager.get_client = lambda: fake
    sync_manager.is_configured = lambda: True
    sync_manager.check_connection = lambda: (True, "ok")
    tx = db.add_transaction(uid, "Steamboat", date.today(), 60.0, db.category_uuid("Food and Beverage"))
    sid = db.add_split(uid, tx, "Aina", 20)
    pid = db.add_payment(uid, sid, 5, date.today(), "cash")
    assert sync_manager.sync_now(uid)["ok"] and fake.store["bill_splits"][sid]["amount"] == 20
    assert fake.store["split_payments"][pid]["amount"] == 5
    rid = "22222222-2222-2222-2222-222222222222"
    fake.store["bill_splits"][rid] = dict(id=rid, user_id=uid, transaction_id=tx, person_name="Mira", amount=20.0,
        is_settled=0, settled_at=None, created_at="2026-12-01T00:00:00.000+00:00",
        updated_at="2026-12-01T00:00:00.000+00:00", is_deleted=0)
    sync_manager.sync_now(uid)
    assert db.split_total(tx) == 40.0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
