import test from "node:test";
import assert from "node:assert/strict";

import { highlightLine } from "../../extension/src/visualizer/highlight.js";

test("highlights keywords, strings, numbers, comments and calls", () => {
  const html = highlightLine('for i in range(10):  # loop "x"');
  assert.ok(html.includes('<span class="tk-kw">for</span>'));
  assert.ok(html.includes('<span class="tk-fn">range</span>('));
  assert.ok(html.includes('<span class="tk-num">10</span>'));
  assert.ok(html.includes('<span class="tk-com"># loop &quot;x&quot;</span>'));
});

test("strings are not mistaken for comments and HTML is escaped", () => {
  const html = highlightLine('s = "<b>#not a comment</b>"');
  assert.ok(html.includes('<span class="tk-str">&quot;&lt;b&gt;#not a comment&lt;/b&gt;&quot;</span>'));
  assert.ok(!html.includes("<b>"));
  assert.ok(!html.includes("tk-com"));
});

test("plain text round-trips", () => {
  const text = "a = b + c";
  assert.equal(highlightLine(text).replace(/<[^>]+>/g, ""), text);
});
