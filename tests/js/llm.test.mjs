import test from "node:test";
import assert from "node:assert/strict";

import { extractJson } from "../../extension/src/lib/llm/parse.js";
import { buildUserPrompt, numberLines } from "../../extension/src/lib/llm/prompt.js";

const TRACE = { title: "T", steps: [{ description: "s", data_structures: [] }] };

test("extractJson accepts raw, fenced and prose-wrapped JSON", () => {
  assert.equal(extractJson(JSON.stringify(TRACE)).title, "T");
  assert.equal(extractJson("```json\n" + JSON.stringify(TRACE) + "\n```").steps.length, 1);
  assert.equal(extractJson("Sure! Here it is: " + JSON.stringify(TRACE) + " Hope it helps.").title, "T");
});

test("extractJson reports truncated responses", () => {
  assert.throws(() => extractJson('{"title": "T", "steps": [{"desc'), /cut off/);
  assert.throws(() => extractJson("no json here"), /did not return JSON/);
});

test("prompt numbers code lines and includes the test input", () => {
  assert.equal(numberLines("a\nb"), "  1| a\n  2| b");
  const prompt = buildUserPrompt({ problemTitle: "Two Sum", language: "Python3", code: "x = 1", testInput: "nums=[1]" });
  assert.ok(prompt.includes("Problem: Two Sum"));
  assert.ok(prompt.includes("Test Input: nums=[1]"));
  assert.ok(prompt.includes("  1| x = 1"));
});
