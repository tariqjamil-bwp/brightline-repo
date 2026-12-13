"""Which open invoices are due on or before the payment run?

Run from py/: uv run python -m brightline_ap.due_by_friday 2027-03-05
"""

import os
import sys
from dataclasses import dataclass
from datetime import date

from brightline_ap.data import read_data, records
from brightline_ap.due_date import due_date, parse_terms, pay_by


@dataclass(frozen=True)
class DueInvoice:
    due: str
    number: str
    vendor: str
    cents: int


def usd(cents: int) -> str:
    return f"${cents // 100:,}.{cents % 100:02d}"


def checked_date(stated: str, number: str) -> str:
    """A stated due date must be a real calendar date, or the run stops and names the invoice."""
    try:
        if date.fromisoformat(stated).isoformat() == stated:
            return stated
    except ValueError:
        pass
    raise ValueError(f"Invoice {number} has a bad due date: {stated}")


def due_by(invoices_csv: str, vendors_csv: str, cutoff: str, weekend_rule: bool = False) -> list[DueInvoice]:
    names = {v["vendor_id"]: v["vendor_name"] for v in records(vendors_csv)}
    out: list[DueInvoice] = []
    for r in records(invoices_csv):
        if r["status"] != "open":
            continue
        due = checked_date(r["due_date"] or due_date(r["invoice_date"], parse_terms(r["terms"])), r["invoice_number"])
        if weekend_rule:
            due = pay_by(due)
        if due <= cutoff:
            out.append(DueInvoice(due, r["invoice_number"], names.get(r["vendor_id"], r["vendor_id"]), int(r["amount_cents"])))
    return sorted(out, key=lambda d: (d.due, d.number))


def main() -> None:
    cutoff = sys.argv[1] if len(sys.argv) > 1 else "2027-03-05"
    weekend_rule = os.environ.get("PAY_WEEKEND_RULE") == "on"
    if weekend_rule:
        print("weekend rule: on")
    found = due_by(read_data("invoices.csv"), read_data("vendors.csv"), cutoff, weekend_rule)
    for d in found:
        print(f"{d.due}  {d.number}  {d.vendor}  {usd(d.cents)}")
    print(f"{len(found)} invoices, total {usd(sum(d.cents for d in found))}")


if __name__ == "__main__":
    main()
