import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const script = join(import.meta.dirname, "..", "scripts", "check-no-secret-output.sh");

function fixture(line: string | null): string {
  const root = mkdtempSync(join(tmpdir(), "nosecret-"));
  for (const d of ["src", "scripts", "py/brightline_ap"]) mkdirSync(join(root, d), { recursive: true });
  if (line !== null) writeFileSync(join(root, "src", "a.ts"), `${line}\n`);
  return root;
}

const run = (root: string) => spawnSync("bash", [script, root], { encoding: "utf8" });

test("passes when no logging call names a secret", () => {
  assert.equal(run(fixture('console.log("hello");')).status, 0);
});

test("fails on a debug call that prints the key, naming the file and line", () => {
  const r = run(fixture("console.debug(`GET ${path} key=${o.key}`);"));
  assert.equal(r.status, 1);
  assert.match(r.stderr, /src\/a\.ts:1:/);
});

test("fails on a Python print of a token", () => {
  const root = fixture(null);
  writeFileSync(join(root, "py", "brightline_ap", "x.py"), 'print(f"token={token}")\n');
  assert.equal(run(root).status, 1);
});

test("fails, not passes, when a folder is missing", () => {
  const r = run(join(tmpdir(), "does-not-exist-nosecret"));
  assert.equal(r.status, 2);
});

test("passes on the real repository", () => {
  assert.equal(run(join(import.meta.dirname, "..")).status, 0);
});
