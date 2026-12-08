// The extension API: Firefox and Zen's promise-based `browser`, else Chrome's `chrome`.
// Null when the panel is opened as a plain page (local preview / development).

export const ext = globalThis.browser ?? globalThis.chrome ?? null;

/** True when running as the installed extension (extension APIs available). */
export const isExtension = Boolean(ext?.scripting);
