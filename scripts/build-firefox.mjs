// Build the Firefox / Zen version of the extension into dist/firefox.
//
// The sources are shared with Chrome; only the manifest differs. It is derived from
// extension/manifest.json so the version, permissions and icons never drift apart:
// Chrome's side panel becomes Firefox's sidebar and the service worker becomes an
// event page.
//
//   node scripts/build-firefox.mjs

import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

/** Stable add-on ID: Firefox keys the extension's storage on it, so never change it. */
export const GECKO_ID = "{eefeccaf-01e0-43a1-9eb6-8b9bd6755d04}";

/** Firefox 128 is the first release with scripting.executeScript({ world: "MAIN" }). */
export const MIN_FIREFOX = "128.0";

/** Turn the Chrome manifest into a Firefox one. Pure: returns a new object. */
export function firefoxManifest(chrome) {
  const { side_panel: sidePanel, minimum_chrome_version: _minChrome, ...rest } = chrome;
  return {
    ...rest,
    description: chrome.description.replace("Chrome's side panel", "the browser sidebar"),
    permissions: chrome.permissions.filter((p) => p !== "sidePanel"),
    background: { scripts: [chrome.background.service_worker] },
    sidebar_action: {
      default_title: "Code Visualizer",
      default_panel: sidePanel.default_path,
      default_icon: chrome.icons,
      open_at_install: false,
    },
    browser_specific_settings: {
      gecko: {
        id: GECKO_ID,
        strict_min_version: MIN_FIREFOX,
        // The solution read from the LeetCode page runs inside the extension and is never
        // sent anywhere, so the add-on collects no data.
        data_collection_permissions: { required: ["none"] },
      },
    },
  };
}

export function buildFirefox(root, outDir = join(root, "dist", "firefox")) {
  const src = join(root, "extension");
  rmSync(outDir, { recursive: true, force: true });
  mkdirSync(outDir, { recursive: true });
  cpSync(join(src, "src"), join(outDir, "src"), { recursive: true });
  cpSync(join(src, "icons"), join(outDir, "icons"), { recursive: true });
  // Pyodide and the tracer (scripts/vendor-pyodide.mjs), which run the Python solutions.
  cpSync(join(src, "vendor"), join(outDir, "vendor"), { recursive: true });
  const chrome = JSON.parse(readFileSync(join(src, "manifest.json"), "utf8"));
  writeFileSync(join(outDir, "manifest.json"), `${JSON.stringify(firefoxManifest(chrome), null, 2)}\n`);
  return outDir;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const root = join(dirname(fileURLToPath(import.meta.url)), "..");
  console.log(buildFirefox(root));
}
