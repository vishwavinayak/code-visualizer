// Settings storage: chrome.storage.local inside the extension, localStorage when the
// side panel is opened as a plain page (local preview / development).

const chromeStore = typeof chrome !== "undefined" && chrome?.storage?.local ? chrome.storage.local : null;
const LOCAL_KEY = "codeviz-settings";

function readLocal() {
  try {
    return JSON.parse(localStorage.getItem(LOCAL_KEY) || "{}") || {};
  } catch {
    return {};
  }
}

/** True when running as the installed extension (chrome.* APIs available). */
export const isExtension = Boolean(chromeStore);

export async function loadSettings(keys) {
  if (chromeStore) return (await chromeStore.get(keys)) || {};
  const all = readLocal();
  return Object.fromEntries(keys.filter((k) => k in all).map((k) => [k, all[k]]));
}

export async function saveSettings(values) {
  if (chromeStore) return chromeStore.set(values);
  try {
    localStorage.setItem(LOCAL_KEY, JSON.stringify({ ...readLocal(), ...values }));
  } catch {
    /* storage unavailable: settings last for this session only */
  }
}
