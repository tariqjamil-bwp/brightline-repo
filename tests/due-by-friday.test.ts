import { test } from "node:test";
import assert from "node:assert/strict";
import { readData } from "../src/csv.ts";
import { dueBy, report } from "../src/due-by-friday.ts";

const vendors = readData("vendors.csv");

test("eight invoices, $19,229.53, are due by Friday, March 5", () => {
  const list = dueBy(readData("invoices.csv"), vendors, "2027-03-05");
  assert.equal(list.length, 8);
  assert.equal(list.reduce((s, r) => s + r.cents, 0), 1922953);
  assert.match(report(list), /8 invoices, total \$19,229\.53$/);
});

test("an invoice due exactly on the cutoff is included", () => {
  const csv = "invoice_number,vendor_id,invoice_date,due_date,terms,amount_cents,status\nINV-9001,V001,2027-02-03,2027-03-05,Net 30,100,open\n";
  assert.deepEqual(dueBy(csv, vendors, "2027-03-05").map((r) => r.number), ["INV-9001"]);
});

test("an empty due date with unknown terms stops the run", () => {
  const csv = "invoice_number,vendor_id,invoice_date,due_date,terms,amount_cents,status\nINV-9002,V001,2027-01-28,,Net 10,100,open\n";
  assert.throws(() => dueBy(csv, vendors, "2027-03-05"), /Unknown terms: Net 10/);
});

test("Windows line endings give the same answer", () => {
  const crlf = readData("invoices.csv").replace(/\r?\n/g, "\r\n");
  assert.equal(dueBy(crlf, vendors, "2027-03-05").length, 8);
});

test("with the weekend rule on, 10 invoices and $33,109.53 are due by March 5", () => {
  const list = dueBy(readData("invoices.csv"), vendors, "2027-03-05", { weekendRule: true });
  assert.equal(list.length, 10);
  assert.equal(list.reduce((s, r) => s + r.cents, 0), 3310953);
});

test("with the weekend rule off, the answer is unchanged", () => {
  assert.equal(dueBy(readData("invoices.csv"), vendors, "2027-03-05", { weekendRule: false }).length, 8);
});

test("a stated due date that is not a real date stops the run, with the rule off or on", () => {
  const header = "invoice_number,vendor_id,invoice_date,due_date,terms,amount_cents,status\n";
  for (const bad of ["03/05/2027", "2027-02-31"]) {
    const csv = header + `INV-9003,V001,2027-02-03,${bad},Net 30,100,open\n`;
    assert.throws(() => dueBy(csv, vendors, "2027-03-05"), new RegExp(`INV-9003 has a bad due date: ${bad.replace(/\//g, "\\/")}`));
    assert.throws(() => dueBy(csv, vendors, "2027-03-05", { weekendRule: true }), /bad due date/);
  }
});
