// Tiny dependency-free syntax highlighter for the languages LeetCode supports.
// It works line by line (good enough for solution code) and returns escaped HTML.

import { esc } from "./renderer.js";

const HL_KEYWORDS = new Set((
  "and as assert async await break case catch class const continue def default del do elif else enum " +
  "except export extends final finally fn for from func function go if impl import in instanceof interface is " +
  "lambda let loop match mut new nonlocal not or package pass private protected public pub raise return " +
  "static struct switch throw throws try type typeof using var void while with yield"
).split(" "));

const HL_LITERALS = new Set("true false True False None null nil nullptr undefined self this super NaN Infinity".split(" "));

const HL_TYPES = new Set((
  "int long short byte char bool boolean float double string String str list dict set tuple object " +
  "List Dict Set Tuple Optional Deque deque defaultdict Counter heapq bisect vector map unordered_map " +
  "unordered_set queue stack priority_queue pair auto unsigned size_t Integer Long Character Boolean " +
  "ArrayList HashMap HashSet LinkedList ArrayDeque PriorityQueue TreeNode ListNode Node Map Array Math Solution"
).split(" "));

const HL_BUILTINS = new Set((
  "len range print min max sum abs sorted reversed enumerate zip map filter any all append pop popleft " +
  "appendleft push push_back pop_back emplace_back insert remove get add put size length heappush heappop " +
  "heapify keys values items sort reverse split join"
).split(" "));

const HL_TOKEN = /(\/\/.*$|#(?!include).*$|\/\*.*?(?:\*\/|$))|("(?:\\.|[^"\\])*"?|'(?:\\.|[^'\\])*'?|`(?:\\.|[^`\\])*`?)|(\b(?:0x[\da-f]+|\d+(?:\.\d+)?(?:e[+-]?\d+)?)[lLfF]?\b)|(@?[A-Za-z_$][\w$]*)(\s*\()?/gi;

function hlWord(word, call) {
  if (HL_KEYWORDS.has(word)) return `<span class="tk-kw">${esc(word)}</span>`;
  if (HL_LITERALS.has(word)) return `<span class="tk-lit">${esc(word)}</span>`;
  if (word.startsWith("@")) return `<span class="tk-dec">${esc(word)}</span>`;
  if (HL_TYPES.has(word) || /^[A-Z][A-Za-z0-9]*$/.test(word)) return `<span class="tk-type">${esc(word)}</span>`;
  if (call || HL_BUILTINS.has(word)) return `<span class="tk-fn">${esc(word)}</span>`;
  return esc(word);
}

/** Highlight a single line of code; returns HTML. */
export function highlightLine(line) {
  return tokenizeLine(line).html;
}

/**
 * Highlight a whole source file; returns one HTML string per line. Unlike
 * highlightLine it follows block comments across lines, such as the
 * `/** Definition for a binary tree node ... *\/` header of C++ and Java stubs.
 */
export function highlightCode(code) {
  let inBlock = false;
  return code.split("\n").map((line) => {
    if (!inBlock) {
      const { html, open } = tokenizeLine(line);
      inBlock = open;
      return html;
    }
    const close = line.indexOf("*/");
    if (close === -1) return line ? `<span class="tk-com">${esc(line)}</span>` : "";
    const rest = tokenizeLine(line.slice(close + 2));
    inBlock = rest.open;
    return `<span class="tk-com">${esc(line.slice(0, close + 2))}</span>${rest.html}`;
  });
}

/** Tokenize one line. `open` is true when it ends inside an unclosed block comment. */
function tokenizeLine(line) {
  let out = "";
  let last = 0;
  let open = false;
  HL_TOKEN.lastIndex = 0;
  let m;
  while ((m = HL_TOKEN.exec(line))) {
    if (m.index > last) out += esc(line.slice(last, m.index));
    const [whole, comment, str, num, word, call] = m;
    if (comment) open = comment.startsWith("/*") && !(comment.length >= 4 && comment.endsWith("*/"));
    if (comment) out += `<span class="tk-com">${esc(comment)}</span>`;
    else if (str) out += `<span class="tk-str">${esc(str)}</span>`;
    else if (num) out += `<span class="tk-num">${esc(num)}</span>`;
    else if (word) out += hlWord(word, Boolean(call)) + (call ? esc(call) : "");
    else out += esc(whole);
    last = m.index + whole.length;
    if (!whole.length) HL_TOKEN.lastIndex++;
  }
  return { html: out + esc(line.slice(last)), open };
}
