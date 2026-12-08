"""Evaluate Gemini receipt extraction against hand-labelled receipts (Chapter 6).

    python tools/evaluate_gemini.py --labels IPECS_ground_truth_resit.xlsx --images resit_photos

--labels : the filled-in template (sheets 'Receipts' and 'Items', rows R000 = example are ignored)
--images : folder with the receipt photos named as in the 'file_name' column
--out    : output folder (default: evaluation_results)

Gemini is called exactly as IPECS calls it (same image resizing, same prompt, same category list). Every answer
is saved in <out>/gemini_cache.json, so running the script again does NOT call Gemini again for receipts that
were already read (delete the cache to re-run them).

WHAT IS MEASURED
1. Fields (per receipt): merchant, date and total are each either correct or wrong -> accuracy.
   merchant correct = names match after ignoring case/punctuation (similarity >= 0.8, or one contains the other),
                      or the brand matches after removing legal words (Sdn Bhd, Berhad ...) and the branch in brackets
   date correct     = exactly the same day
   total correct    = difference at most RM 0.01
2. Item detection (did Gemini list the purchased items?):
   TP = a real item that Gemini also listed (matched by name similarity >= 0.6, or same amount + similar name)
   FP = an item Gemini listed that is not on the receipt (e.g. a discount line, or invented)
   FN = a real item that Gemini missed
   precision = TP / (TP + FP)   recall = TP / (TP + FN)   F1 = 2PR / (P + R)
3. Item category (for the matched items): precision, recall and F1 per category, macro and weighted averages,
   accuracy, and a confusion matrix (rows = real category, columns = Gemini's category).
4. Time per receipt (seconds), and how many receipts were read within the 5-second target (NFR01).
"""
import argparse
import difflib
import json
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

CATEGORIES = ["Food and Beverage", "Groceries", "Transport", "Utilities", "Education", "Health", "Entertainment",
              "Shopping"]


# ---------------------------------------------------------------- helpers
def norm(text) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(text or "").lower()))


def similar(a, b) -> float:
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


LEGAL = {"sdn", "bhd", "berhad", "holding", "holdings", "marketing", "trading", "global", "enterprise", "the", "via"}


def brand(text) -> str:
    """Shop name without legal words and branch details: 'ECO-SHOP MARKETING BERHAD (EBN)' -> 'eco shop',
    'NINSO (1Borneo Hypermall)' -> 'ninso'. Brackets hold the branch, so they are dropped."""
    t = re.sub(r"\(.*?\)", " ", str(text or ""))
    return " ".join(w for w in norm(t).split() if w not in LEGAL)


def merchant_ok(truth, pred) -> bool:
    """Same shop: full names similar, or the brand (name without Sdn Bhd / branch) matches, e.g. the label
    'NINSO (1Borneo Hypermall)' and Gemini's 'NINSO GLOBAL SDN BHD'. A misspelled brand ('SERVAIS') is wrong."""
    t, p = norm(truth), norm(pred)
    if not (t and p):
        return False
    if similar(t, p) >= 0.8 or t in p or p in t:
        return True
    bt, bp = brand(truth), brand(pred)
    if not (bt and bp):
        return False
    return bt == bp or bt.startswith(bp + " ") or bp.startswith(bt + " ") or bt.split()[0] == bp.split()[0]


def to_date(v):
    if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == "":
        return None
    if isinstance(v, (datetime, pd.Timestamp)):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip()[:10])
    except ValueError:
        return None


def to_money(v):
    try:
        return round(float(str(v).replace("RM", "").replace(",", "").strip()), 2)
    except (TypeError, ValueError):
        return None


def match_items(truth, pred):
    """Greedy one-to-one matching of real items to Gemini's items. Returns (pairs, unmatched_truth, unmatched_pred)."""
    cands = []
    for i, t in enumerate(truth):
        for j, p in enumerate(pred):
            s = similar(t["name"], p["name"])
            same_amount = t["amount"] is not None and p["amount"] is not None and abs(t["amount"] - p["amount"]) <= 0.01
            if s >= 0.6 or (same_amount and s >= 0.3):
                cands.append((s + (0.2 if same_amount else 0.0), i, j))
    cands.sort(reverse=True)
    used_t, used_p, pairs = set(), set(), []
    for _, i, j in cands:
        if i not in used_t and j not in used_p:
            used_t.add(i); used_p.add(j); pairs.append((i, j))
    return (pairs, [i for i in range(len(truth)) if i not in used_t], [j for j in range(len(pred)) if j not in used_p])


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


# ---------------------------------------------------------------- Gemini call (same path as IPECS)
def read_with_gemini(path: Path, categories, retries=3, wait=20):
    """One receipt, exactly as IPECS reads it. A busy service (HTTP 503) or a time-out is tried again after `wait`
    seconds, up to `retries` times; the time of the successful attempt is returned."""
    from src.ocr_module import decode_image, to_jpeg_bytes
    from utils import gemini_helper
    jpeg = to_jpeg_bytes(decode_image(path.read_bytes()))
    for attempt in range(1, retries + 1):
        t0 = time.time()
        try:
            data = gemini_helper.extract_receipt_fields(jpeg, categories)
            return data, round(time.time() - t0, 2)
        except gemini_helper.NetworkError as e:
            if attempt == retries:
                raise
            print(f"      attempt {attempt} failed ({str(e)[:60]}), waiting {wait} s ...")
            time.sleep(wait)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--out", default="evaluation_results")
    ap.add_argument("--pause", type=float, default=4.0, help="seconds to wait between Gemini calls (free-tier limit)")
    ap.add_argument("--timeout", type=float, default=60.0,
                    help="seconds before a Gemini call counts as failed (IPECS itself uses 20 s; a longer limit here "
                         "measures reading quality instead of network speed)")
    ap.add_argument("--retries", type=int, default=3, help="tries per receipt when Gemini is busy or slow")
    args = ap.parse_args()
    import os
    os.environ["GEMINI_TIMEOUT"] = str(args.timeout)        # read by utils/config.py, which is imported later
    out = Path(args.out); out.mkdir(exist_ok=True)
    cache_file = out / "gemini_cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}

    rec = pd.read_excel(args.labels, sheet_name="Receipts", dtype={"receipt_id": str})
    items = pd.read_excel(args.labels, sheet_name="Items", dtype={"receipt_id": str})
    rec.columns = [c.split(" ")[0] for c in rec.columns]          # 'date (YYYY-MM-DD)' -> 'date'
    items.columns = [c.split(" ")[0] for c in items.columns]
    rec = rec[rec["receipt_id"].notna() & (rec["receipt_id"].str.strip() != "") & (rec["receipt_id"] != "R000")]
    items = items[items["receipt_id"].notna() & (items["receipt_id"] != "R000")]
    print(f"{len(rec)} labelled receipts, {len(items)} labelled items")

    per_receipt, item_rows = [], []
    det_tp = det_fp = det_fn = 0
    y_true, y_pred = [], []
    for _, r in rec.iterrows():
        rid = r["receipt_id"].strip()
        path = Path(args.images) / str(r["file_name"]).strip()
        if rid not in cache or cache[rid].get("error"):              # failed last time -> try again
            if not path.exists():
                print(f"  {rid}: photo {path} not found - skipped"); continue
            try:
                data, secs = read_with_gemini(path, CATEGORIES, retries=args.retries)
                cache[rid] = {"data": data, "seconds": secs, "error": None}
            except Exception as e:
                cache[rid] = {"data": None, "seconds": None, "error": f"{type(e).__name__}: {e}"}
            cache_file.write_text(json.dumps(cache, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
            print(f"  {rid}: read in {cache[rid]['seconds']} s" + (f"  ERROR {cache[rid]['error']}" if cache[rid]["error"] else ""))
            time.sleep(args.pause)
        c = cache[rid]
        d = c["data"] or {}
        truth_is_receipt = str(r.get("is_receipt", "Y")).strip().upper() != "N"
        pred_is_receipt = str(d.get("is_receipt", True)).strip().lower() != "false" if c["data"] else None
        t_items = [{"name": str(x["item_name"]), "amount": to_money(x["amount"]), "category": str(x["category"]).strip()}
                   for _, x in items[items["receipt_id"].str.strip() == rid].iterrows()]
        p_items = [{"name": str(x.get("name") or ""), "amount": to_money(x.get("amount")),
                    "category": (x.get("category") or "UNKNOWN")} for x in (d.get("items") or [])]
        pairs, miss_t, extra_p = match_items(t_items, p_items)
        det_tp += len(pairs); det_fn += len(miss_t); det_fp += len(extra_p)
        for i, j in pairs:
            y_true.append(t_items[i]["category"]); y_pred.append(p_items[j]["category"] or "UNKNOWN")
            item_rows.append({"receipt_id": rid, "result": "TP (found)", "real item": t_items[i]["name"],
                              "Gemini item": p_items[j]["name"], "real RM": t_items[i]["amount"],
                              "Gemini RM": p_items[j]["amount"], "real category": t_items[i]["category"],
                              "Gemini category": p_items[j]["category"],
                              "category correct": t_items[i]["category"] == p_items[j]["category"]})
        for i in miss_t:
            item_rows.append({"receipt_id": rid, "result": "FN (missed)", "real item": t_items[i]["name"],
                              "real RM": t_items[i]["amount"], "real category": t_items[i]["category"]})
        for j in extra_p:
            item_rows.append({"receipt_id": rid, "result": "FP (extra)", "Gemini item": p_items[j]["name"],
                              "Gemini RM": p_items[j]["amount"], "Gemini category": p_items[j]["category"]})
        t_total, p_total = to_money(r.get("total")), to_money(d.get("amount"))
        per_receipt.append({
            "receipt_id": rid, "seconds": c["seconds"], "error": c["error"],
            "is_receipt correct": (pred_is_receipt == truth_is_receipt) if pred_is_receipt is not None else False,
            "real merchant": r.get("merchant"), "Gemini merchant": d.get("merchant"),
            "merchant correct": merchant_ok(r.get("merchant"), d.get("merchant")),
            "real date": to_date(r.get("date")), "Gemini date": to_date(d.get("date")),
            "date correct": to_date(r.get("date")) is not None and to_date(r.get("date")) == to_date(d.get("date")),
            "real total": t_total, "Gemini total": p_total,
            "total correct": t_total is not None and p_total is not None and abs(t_total - p_total) <= 0.01,
            "real items": len(t_items), "Gemini items": len(p_items), "items found (TP)": len(pairs),
            "items missed (FN)": len(miss_t), "extra items (FP)": len(extra_p)})

    pr = pd.DataFrame(per_receipt)
    if pr.empty:
        print("Nothing to evaluate."); return
    ok = pr[pr["error"].isna()]                    # receipts Gemini answered
    ok_ids = set(ok["receipt_id"])
    it = pd.DataFrame(item_rows)
    it_ok = it[it["receipt_id"].isin(ok_ids)] if not it.empty else it
    cnt = it_ok["result"].value_counts() if not it_ok.empty else {}
    tp, fp, fn = int(cnt.get("TP (found)", 0)), int(cnt.get("FP (extra)", 0)), int(cnt.get("FN (missed)", 0))
    P, R, F = prf(tp, fp, fn)
    Pa, Ra, Fa = prf(det_tp, det_fp, det_fn)
    found = it_ok[it_ok["result"] == "TP (found)"] if not it_ok.empty else it_ok
    secs = ok["seconds"].dropna()
    acc = lambda df, col: df[col].mean() if len(df) else None
    summary = [
        ("Receipts evaluated", len(pr)), ("Receipts Gemini answered", len(ok)),
        ("Receipts Gemini could not read (errors)", int(pr["error"].notna().sum())),
        ("--- on the receipts Gemini answered ---", ""),
        ("Merchant accuracy", acc(ok, "merchant correct")), ("Date accuracy", acc(ok, "date correct")),
        ("Total amount accuracy", acc(ok, "total correct")),
        ("All three fields correct", (ok["merchant correct"] & ok["date correct"] & ok["total correct"]).mean() if len(ok) else None),
        ("Item detection TP (found)", tp), ("Item detection FP (extra)", fp), ("Item detection FN (missed)", fn),
        ("Item detection precision", P), ("Item detection recall", R), ("Item detection F1", F),
        ("Item category accuracy (found items)", (found["real category"] == found["Gemini category"]).mean() if len(found) else None),
        ("Mean time per receipt (s)", secs.mean() if len(secs) else None),
        ("Fastest / slowest (s)", f"{secs.min():.2f} / {secs.max():.2f}" if len(secs) else None),
        ("Receipts read within 5 s (NFR01)", (secs <= 5).mean() if len(secs) else None),
        ("--- on all receipts (an error counts as wrong) ---", ""),
        ("All three fields correct (all receipts)", (pr["merchant correct"] & pr["date correct"] & pr["total correct"]).mean()),
        ("Item detection F1 (all receipts)", Fa)]
    y_true = list(found["real category"]) if len(found) else []
    y_pred = list(found["Gemini category"].fillna("UNKNOWN")) if len(found) else []
    labels = [c for c in CATEGORIES if c in set(y_true) | set(y_pred)] + \
             sorted((set(y_true) | set(y_pred)) - set(CATEGORIES))
    cat_report = pd.DataFrame(classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0)).T \
        if y_true else pd.DataFrame()
    cm = pd.DataFrame(confusion_matrix(y_true, y_pred, labels=labels), index=[f"real: {l}" for l in labels],
                      columns=[f"Gemini: {l}" for l in labels]) if y_true else pd.DataFrame()

    xlsx = out / "gemini_evaluation.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame(summary, columns=["Measure", "Value"]).to_excel(w, sheet_name="Summary", index=False)
        cat_report.round(3).to_excel(w, sheet_name="Category report")
        cm.to_excel(w, sheet_name="Confusion matrix")
        pr.to_excel(w, sheet_name="Per receipt", index=False)
        pd.DataFrame(item_rows).to_excel(w, sheet_name="Items", index=False)
    _style(xlsx)
    try:                                                       # optional picture of the confusion matrix
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        if not cm.empty:
            fig, ax = plt.subplots(figsize=(1.1 * len(labels) + 3, 1.0 * len(labels) + 2))
            ax.imshow(cm.values, cmap="Greens")
            ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right"); ax.set_yticks(range(len(labels)), labels)
            ax.set_xlabel("Gemini category"); ax.set_ylabel("Real category"); ax.set_title("Item category confusion matrix")
            for i in range(len(labels)):
                for j in range(len(labels)):
                    ax.text(j, i, cm.values[i, j], ha="center", va="center")
            fig.tight_layout(); fig.savefig(out / "confusion_matrix.png", dpi=200)
    except ImportError:
        pass
    for name, val in summary:
        print(f"{name:50s} {val:.3f}" if isinstance(val, float) else f"{name:50s} {val}")
    print(f"\nSaved {xlsx}")


def _style(path):
    """Readable widths, percentages, and a colour scale on the confusion matrix."""
    from openpyxl import load_workbook
    from openpyxl.formatting.rule import ColorScaleRule
    from openpyxl.styles import Font
    wb = load_workbook(path)
    for ws in wb.worksheets:
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(45, max(10, max(len(str(c.value or "")) for c in col) + 2))
        for row in ws.iter_rows():
            for c in row:
                c.font = Font(name="Arial", bold=c.row == 1 or (ws.title != "Summary" and c.column == 1 and ws.title != "Per receipt" and ws.title != "Items"))
    ws = wb["Summary"]
    for r in range(2, ws.max_row + 1):
        name = ws.cell(r, 1).value or ""
        if any(k in name for k in ("accuracy", "precision", "recall", "F1", "within 5 s", "correct")):
            ws.cell(r, 2).number_format = "0.0%"
        elif "time" in name:
            ws.cell(r, 2).number_format = "0.00"
    cm = wb["Confusion matrix"]
    if cm.max_row > 1:
        cm.conditional_formatting.add(f"B2:{cm.cell(cm.max_row, cm.max_column).coordinate}",
                                      ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="12B8A6"))
    wb.save(path)


if __name__ == "__main__":
    main()
