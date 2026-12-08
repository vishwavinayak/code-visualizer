import { strict as assert } from "node:assert";
import { existsSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { isPython } from "../../extension/src/lib/python/run.js";
import { PYODIDE_FILES, tracerInSync } from "../../scripts/vendor-pyodide.mjs";

const root = fileURLToPath(new URL("../..", import.meta.url));

test("Python is run for LeetCode's Python languages and for pasted Solution classes", () => {
  assert.ok(isPython("Python3", ""));
  assert.ok(isPython("Python", ""));
  assert.ok(!isPython("C++", "class Solution:\n    def f(self):\n        pass"));
  const pasted = "class Solution:\n    def twoSum(self, nums, target):\n        return []";
  assert.ok(isPython("Unknown", pasted));
  assert.ok(isPython("", pasted));
  assert.ok(!isPython("Unknown", "class Solution {\npublic:\n    int f() { return 1; }\n};"));
});

test("the extension's tracer is the CLI's tracer", { skip: !existsSync(`${root}/extension/vendor`) && "run npm install first" }, () => {
  assert.ok(tracerInSync(root), "extension/vendor/tracer.py is stale: run npm run vendor");
  for (const file of PYODIDE_FILES) assert.ok(existsSync(`${root}/extension/vendor/pyodide/${file}`), file);
});
