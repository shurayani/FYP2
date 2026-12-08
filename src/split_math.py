"""Split-bill arithmetic (no Streamlit here, so it can be tested on its own)."""


def allocate_by_item(rows, people, paid):
    """Split a bill item by item. rows = [(amount, [people who had it])]; an item nobody ticked counts as the first
    person's (you). Tax, service charge or discount = what was paid minus the items, shared in proportion to what
    each person had. Returns ({person: RM}, {person: items subtotal}) in whole sen, adding up exactly to `paid`.
    Example: combo RM 40 shared by 4 + drink RM 6 (Aina), 5 % tax -> paid RM 48.30:
    Aina 10 + 6 = 16 -> 16.80; the other three 10 each -> 10.50."""
    sub = {p: 0.0 for p in people}
    for amt, who in rows:
        who = [w for w in who if w in sub] or [people[0]]
        for w in who:
            sub[w] += float(amt) / len(who)
    items_sum = sum(sub.values())
    exact = {p: (sub[p] * paid / items_sum if items_sum > 0 else 0.0) for p in people}
    target = int(round(paid * 100))
    cents = {p: int(exact[p] * 100) for p in people}                    # round down, then hand out what is left
    left = target - sum(cents.values())
    for p in sorted(people, key=lambda q: -(exact[q] * 100 - int(exact[q] * 100)))[:max(left, 0)]:
        cents[p] += 1
    return {p: cents[p] / 100 for p in people}, {p: round(sub[p], 2) for p in people}
