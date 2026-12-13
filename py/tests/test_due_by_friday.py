import pytest

from brightline_ap import due_by_friday as due_list
from brightline_ap.data import read_data
from brightline_ap.due_by_friday import due_by

VENDORS = read_data("vendors.csv")
HEADER = "invoice_number,vendor_id,invoice_date,due_date,terms,amount_cents,status\n"


def test_eight_invoices_due_by_friday() -> None:
    found = due_by(read_data("invoices.csv"), VENDORS, "2027-03-05")
    assert len(found) == 8
    assert sum(d.cents for d in found) == 1922953


def test_cutoff_day_is_included() -> None:
    csv = HEADER + "INV-9001,V001,2027-02-03,2027-03-05,Net 30,100,open\n"
    assert [d.number for d in due_by(csv, VENDORS, "2027-03-05")] == ["INV-9001"]


def test_rule_line_only_when_flag_is_on(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("sys.argv", ["due_by_friday", "2027-03-05"])
    monkeypatch.delenv("PAY_WEEKEND_RULE", raising=False)
    due_list.main()
    assert "weekend rule" not in capsys.readouterr().out
    monkeypatch.setenv("PAY_WEEKEND_RULE", "on")
    due_list.main()
    out = capsys.readouterr().out
    assert out.startswith("weekend rule: on\n")
    assert out.endswith("10 invoices, total $33,109.53\n")


def test_weekend_rule_on_gives_ten_invoices() -> None:
    found = due_by(read_data("invoices.csv"), VENDORS, "2027-03-05", weekend_rule=True)
    assert len(found) == 10
    assert sum(d.cents for d in found) == 3310953


@pytest.mark.parametrize("bad", ["03/05/2027", "2027-02-31"])
def test_bad_stated_due_date_stops_the_run(bad: str) -> None:
    csv = HEADER + f"INV-9003,V001,2027-02-03,{bad},Net 30,100,open\n"
    with pytest.raises(ValueError, match=f"INV-9003 has a bad due date: {bad}"):
        due_by(csv, VENDORS, "2027-03-05")
