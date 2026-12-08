import test from "node:test";
import assert from "node:assert/strict";

import { highlightCode, highlightLine } from "../../extension/src/visualizer/highlight.js";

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

test("highlightCode follows block comments across lines", () => {
  const lines = highlightCode([
    "/**",
    " * struct TreeNode {",
    " *     int val;",
    " */ class Solution {",
    "int x = 1; /* open",
    "still comment */ return x;",
  ].join("\n"));
  assert.equal(lines.length, 6);
  assert.equal(lines[1], '<span class="tk-com"> * struct TreeNode {</span>');
  assert.ok(!lines[2].includes("tk-type"));
  assert.ok(lines[3].startsWith('<span class="tk-com"> */</span>'));
  assert.ok(lines[3].includes('<span class="tk-kw">class</span>'));
  assert.ok(lines[4].includes('<span class="tk-com">/* open</span>'));
  assert.ok(lines[5].includes('<span class="tk-kw">return</span>'));
});

test("a closed block comment does not swallow the next line", () => {
  const lines = highlightCode("/* note */\nreturn 1");
  assert.ok(lines[1].includes('<span class="tk-kw">return</span>'));
});
