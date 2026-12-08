// Module worker: runs a Python solution under the tracer in Pyodide and posts back a
// trace. It lives in a worker so a slow or endless solution never freezes the panel,
// and Cancel can simply terminate it.

const VENDOR = new URL("../../../vendor/", import.meta.url);
let ready = null;

async function boot() {
  const { loadPyodide } = await import(new URL("pyodide/pyodide.mjs", VENDOR).href);
  const pyodide = await loadPyodide({ indexURL: new URL("pyodide/", VENDOR).href });
  const source = await (await fetch(new URL("tracer.py", VENDOR))).text();
  pyodide.FS.writeFile("/home/pyodide/tracer.py", source);
  pyodide.runPython("import json, tracer");
  return pyodide;
}

self.onmessage = async ({ data }) => {
  try {
    ready ??= boot();
    const pyodide = await ready;
    pyodide.globals.set("CODE", data.code);
    pyodide.globals.set("TEST_INPUT", data.testInput);
    pyodide.globals.set("TITLE", data.title || null);
    pyodide.globals.set("MAX_STEPS", data.maxSteps || 80);
    const json = pyodide.runPython(`
try:
    _out = json.dumps({"ok": True, "trace": tracer.trace_solution(CODE, TEST_INPUT, title=TITLE, max_steps=MAX_STEPS)})
except tracer.TraceError as _err:
    _out = json.dumps({"ok": False, "error": str(_err)})
_out
`);
    self.postMessage(JSON.parse(json));
  } catch (err) {
    self.postMessage({ ok: false, error: `Python could not start: ${err?.message || err}` });
  }
};
