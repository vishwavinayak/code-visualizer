// Extracts the problem title, language, solution code and test input from a
// leetcode.com/problems/* tab.
//
// `extractLeetCodePage` is injected with chrome.scripting.executeScript in the page's
// MAIN world, so it must be fully self-contained (no closures over module scope).
// Running in the MAIN world lets us read the full source from Monaco's text model:
// the editor DOM only contains the lines currently scrolled into view, so scraping
// `.view-line` elements truncates (and can reorder) any solution longer than the viewport.

export function extractLeetCodePage() {
  const out = { title: "", language: "", code: "", codeSource: "", testInput: "", url: location.href };

  // --- Title ---------------------------------------------------------------
  // /problems/<slug>/... or /contest/<contest>/problems/<slug>/...
  const slug = location.pathname.match(/\/problems\/([^/]+)/)?.[1] || "";
  const titleEl =
    document.querySelector('[data-cy="question-title"]') ||
    document.querySelector("div.text-title-large a") ||
    (slug && document.querySelector(`a[href^="/problems/${slug}"]`));
  out.title =
    titleEl?.textContent?.trim() ||
    document.title.replace(/\s*-\s*LeetCode.*$/i, "").trim() ||
    "LeetCode Problem";

  // --- Code: Monaco text model (complete source) ---------------------------
  try {
    const monaco = window.monaco;
    if (monaco?.editor) {
      let model = null;
      const editors = monaco.editor.getEditors?.() || [];
      let bestHeight = -1;
      for (const ed of editors) {
        const md = ed.getModel?.();
        if (!md || md.getLanguageId?.() === "plaintext") continue;
        const h = ed.getDomNode?.()?.offsetHeight || 0;
        if (h > bestHeight) { bestHeight = h; model = md; }
      }
      if (!model) {
        model = monaco.editor.getModels()
          .filter((md) => !md.isDisposed?.() && md.getLanguageId?.() !== "plaintext")
          .sort((a, b) => b.getValueLength() - a.getValueLength())[0] || null;
      }
      if (model) {
        out.code = model.getValue();
        out.language = model.getLanguageId?.() || "";
        out.codeSource = "monaco";
      }
    }
  } catch {
    // fall through to DOM scraping
  }

  // --- Code: DOM fallbacks --------------------------------------------------
  if (!out.code) {
    const lines = Array.from(document.querySelectorAll(".monaco-editor .view-lines .view-line"));
    if (lines.length) {
      out.code = lines
        .map((el) => ({ top: parseFloat(el.style.top) || 0, text: el.textContent.replace(/ /g, " ") }))
        .sort((a, b) => a.top - b.top)
        .map((l) => l.text)
        .join("\n");
      out.codeSource = "dom";
    }
  }
  if (!out.code) {
    const cm = document.querySelector(".cm-editor .cm-content");
    if (cm?.innerText?.trim()) { out.code = cm.innerText; out.codeSource = "codemirror"; }
  }
  if (!out.code) {
    const ta = document.querySelector('textarea[name="code"]');
    if (ta?.value?.trim()) { out.code = ta.value; out.codeSource = "textarea"; }
  }

  // --- Language: the picker button is more specific ("Python3" vs "python") --
  const langBtn =
    document.querySelector('button[data-e2e-locator="lang-selector-button"]') ||
    document.querySelector('button[id*="headlessui-listbox-button"]') ||
    document.querySelector('[data-cy="lang-select"]');
  const btnText = langBtn?.textContent?.trim().split("\n")[0].trim();
  if (btnText) out.language = btnText;
  if (!out.language) out.language = "Unknown";

  // --- Test input ----------------------------------------------------------
  // The Testcase console shows the selected case as one editable field per
  // parameter, each after a "name =" label: join them into "nums = [2,7], target = 9".
  const params = Array.from(document.querySelectorAll('[data-e2e-locator="console-testcase-input"]'))
    .map((el) => {
      const field = el.querySelector(".cm-content, textarea") || el;
      const value = (field.value ?? field.innerText ?? "").trim();
      const label = (el.parentElement?.previousElementSibling?.textContent || "").trim();
      if (!value) return "";
      return /^[A-Za-z_$][\w$]*\s*=$/.test(label) ? `${label} ${value}` : value;
    })
    .filter(Boolean);
  const consoleVal = params.join(", ");
  if (consoleVal) {
    out.testInput = consoleVal;
  } else {
    const desc = document.querySelector('[data-track-load="description_content"]');
    const match = (desc?.innerText || "").match(/Input:\s*([^\n]+)/i);
    if (match?.[1]) out.testInput = match[1].trim();
  }

  return out;
}
