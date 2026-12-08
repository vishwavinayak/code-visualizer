import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { GECKO_ID, MIN_FIREFOX, firefoxManifest } from "../../scripts/build-firefox.mjs";

const chrome = JSON.parse(readFileSync(new URL("../../extension/manifest.json", import.meta.url), "utf8"));
const firefox = firefoxManifest(chrome);

test("swaps the side panel for a sidebar and the service worker for a background script", () => {
  assert.equal(firefox.side_panel, undefined);
  assert.equal(firefox.minimum_chrome_version, undefined);
  assert.ok(!firefox.permissions.includes("sidePanel"));
  assert.equal(firefox.sidebar_action.default_panel, chrome.side_panel.default_path);
  assert.deepEqual(firefox.background, { scripts: [chrome.background.service_worker] });
});

test("keeps version, permissions and hosts in step with Chrome", () => {
  assert.equal(firefox.version, chrome.version);
  assert.equal(firefox.manifest_version, 3);
  assert.deepEqual(firefox.host_permissions, chrome.host_permissions);
  for (const p of ["activeTab", "scripting"]) assert.ok(firefox.permissions.includes(p));
  assert.deepEqual(firefox.host_permissions, ["https://leetcode.com/*"]);
  assert.equal(firefox.content_security_policy.extension_pages, chrome.content_security_policy.extension_pages);
});

test("declares that no data is collected: the code never leaves the browser", () => {
  assert.deepEqual(firefox.browser_specific_settings.gecko.data_collection_permissions, { required: ["none"] });
});

test("declares a stable gecko id and the minimum Firefox version", () => {
  assert.equal(firefox.browser_specific_settings.gecko.id, GECKO_ID);
  assert.equal(firefox.browser_specific_settings.gecko.strict_min_version, MIN_FIREFOX);
  assert.doesNotMatch(firefox.description, /Chrome/);
});

test("does not change the Chrome manifest object", () => {
  assert.ok(chrome.side_panel);
  assert.ok(chrome.permissions.includes("sidePanel"));
});
