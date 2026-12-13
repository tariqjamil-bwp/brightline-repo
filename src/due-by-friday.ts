// Which open invoices are due on or before the payment run?
// Run: npm run due -- 2027-03-05
// With the proposed weekend rule: PAY_WEEKEND_RULE=on npm run due -- 2027-03-05
import { pathToFileURL } from "node:url";
import { readData, rows } from "./csv.ts";
import { dueDate, parseTerms, payBy, weekendRuleOn } from "./due-date.ts";
import { usd } from "./money.ts";

export type DueInvoice = { due: string; number: string; vendor: string; cents: number };

export type DueOptions = { weekendRule?: boolean };

// A stated due date must be a real calendar date, or the run stops and names the invoice.
// Without this, 2027-02-31 would roll over to March 3, and 03/05/2027 would crash the weekend rule.
function checkDate(stated: string, number: string): string {
  const parsed = new Date(`${stated}T00:00:00Z`);
  const valid = /^\d{4}-\d{2}-\d{2}$/.test(stated) && !Number.isNaN(parsed.getTime()) && parsed.toISOString().slice(0, 10) === stated;
  if (!valid) throw new Error(`Invoice ${number} has a bad due date: ${stated}`);
  return stated;
}

export function dueBy(
  invoicesCsv: string,
  vendorsCsv: string,
  cutoff: string,
  { weekendRule = false }: DueOptions = {},
): DueInvoice[] {
  const names: Record<string, string> = Object.fromEntries(rows(vendorsCsv).map(([id, name]) => [id, name]));
  return rows(invoicesCsv)
    .filter((r) => r[6] === "open")
    .map(([number = "", vendorId = "", invoiceDate = "", due = "", terms = "", cents = "0"]) => {
      const stated = checkDate(due || dueDate(invoiceDate, parseTerms(terms)), number);
      return { stated, number, vendorId, cents };
    })
    .map(({ stated, number, vendorId, cents }) => ({
      due: weekendRule ? payBy(stated) : stated,
      number,
      vendor: names[vendorId] ?? vendorId,
      cents: Number(cents),
    }))
    .filter((r) => r.due <= cutoff)
    .sort((a, b) => a.due.localeCompare(b.due) || a.number.localeCompare(b.number));
}

export function report(list: DueInvoice[]): string {
  const lines = list.map((r) => `${r.due}  ${r.number}  ${r.vendor}  ${usd(r.cents)}`);
  const total = list.reduce((sum, r) => sum + r.cents, 0);
  lines.push(`${list.length} invoices, total ${usd(total)}`);
  return lines.join("\n");
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  const cutoff = process.argv[2] ?? "2027-03-05";
  const weekendRule = weekendRuleOn();
  if (weekendRule) console.log("weekend rule: on");
  console.log(report(dueBy(readData("invoices.csv"), readData("vendors.csv"), cutoff, { weekendRule })));
}
