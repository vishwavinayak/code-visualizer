// Copy Pyodide (Python compiled to WebAssembly) and the tracer into extension/vendor,
// so the extension can run Python solutions in the browser. Extensions may not load
// code from the network, so the runtime has to ship inside the package.
//
// Runs on `npm install` (postinstall). The copies are build output: see .gitignore.
//
//   node scripts/vendor-pyodide.mjs

import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

/** The Pyodide files needed to start Python and import the standard library. */
export const PYODIDE_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];

export function vendor(root) {
  const from = join(root, "node_modules", "pyodide");
  if (!existsSync(from)) throw new Error("node_modules/pyodide is missing: run npm install first.");
  const out = join(root, "extension", "vendor");
  rmSync(out, { recursive: true, force: true });
  mkdirSync(join(out, "pyodide"), { recursive: true });
  for (const file of PYODIDE_FILES) copyFileSync(join(from, file), join(out, "pyodide", file));
  // One tracer for the CLI and the extension: src/code_visualizer/tracer.py is the source.
  copyFileSync(join(root, "src", "code_visualizer", "tracer.py"), join(out, "tracer.py"));
  return out;
}

/** True when extension/vendor/tracer.py matches src/code_visualizer/tracer.py. */
export function tracerInSync(root) {
  const copy = join(root, "extension", "vendor", "tracer.py");
  if (!existsSync(copy)) return false;
  return readFileSync(copy, "utf8") === readFileSync(join(root, "src", "code_visualizer", "tracer.py"), "utf8");
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const root = join(dirname(fileURLToPath(import.meta.url)), "..");
  if (process.argv.includes("--check")) {
    // npm run check: refresh a stale tracer copy instead of failing on it.
    if (existsSync(join(root, "node_modules", "pyodide")) && !tracerInSync(root)) console.log(vendor(root));
  } else {
    console.log(vendor(root));
  }
}
