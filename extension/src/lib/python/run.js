// Trace a Python solution by running it. See worker.js and
// src/code_visualizer/tracer.py.

import { normalizeTrace } from "../../visualizer/renderer.js";

/** True for LeetCode's Python languages, or pasted code that looks like a Python Solution. */
export function isPython(language, code) {
  if (/^python/i.test(language || "")) return true;
  if (language && language !== "Unknown") return false;
  return /^\s*class\s+Solution\b[^\n]*:\s*$/m.test(code) && /^\s+def\s+\w+\s*\(\s*self\b/m.test(code);
}

/**
 * Run `code` on `testInput` in a worker and resolve with a normalized trace.
 * Aborting `signal` terminates the worker (and with it any endless loop).
 */
export function runPythonTrace({ code, testInput, title, maxSteps = 80, signal }) {
  return new Promise((resolve, reject) => {
    if (!testInput?.trim()) {
      reject(new Error('Add a test input to run the code, e.g. nums = [2,7,11,15], target = 9'));
      return;
    }
    const worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
    const done = () => {
      worker.terminate();
      signal?.removeEventListener("abort", onAbort);
    };
    const onAbort = () => {
      done();
      reject(new Error("Cancelled."));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
    worker.onmessage = ({ data }) => {
      done();
      if (!data.ok) return reject(new Error(data.error));
      try {
        resolve(normalizeTrace(data.trace));
      } catch (err) {
        reject(err);
      }
    };
    worker.onerror = (e) => {
      done();
      reject(new Error(`Python could not start: ${e.message || "the worker failed to load"}. Run npm install to bundle Pyodide.`));
    };
    worker.postMessage({ code, testInput, title, maxSteps });
  });
}
