// Runs practice code inside the visitor's own browser, in a separate worker that the page can stop at any time.
import { loadPyodide } from "/pyodide/pyodide.mjs";

const ready = loadPyodide({ indexURL: "/pyodide/" }).then((python) => {
  // The code under test has no reason to use the network.
  for (const name of ["fetch", "XMLHttpRequest", "WebSocket", "EventSource", "importScripts"]) {
    try {
      Object.defineProperty(self, name, { value: undefined, configurable: false });
    } catch {
      // Not defined in this browser.
    }
  }
  self.postMessage({ type: "ready" });
  return python;
});
ready.catch(() => self.postMessage({ type: "failed" }));

const RUNNER = `
import copy, io, json, sys, traceback

def _run(source, name, cases):
    results = []
    scope = {"__name__": "practice"}
    stream, sys.stdout = sys.stdout, io.StringIO()
    try:
        try:
            exec(compile(source, "answer.py", "exec"), scope)
        except BaseException:
            return json.dumps({"error": traceback.format_exc(limit=-1), "results": [], "output": sys.stdout.getvalue()[-2000:]})
        function = scope.get(name)
        if not callable(function):
            return json.dumps({"error": f"Define a function called {name}.", "results": [], "output": ""})
        for case in json.loads(cases):
            try:
                actual = function(*copy.deepcopy(case["input"]))
                results.append({"passed": actual == case["output"], "actual": repr(actual)[:300], "error": ""})
            except BaseException as error:
                results.append({"passed": False, "actual": "", "error": f"{type(error).__name__}: {error}"[:300]})
        return json.dumps({"error": "", "results": results, "output": sys.stdout.getvalue()[-2000:]})
    finally:
        sys.stdout = stream
`;

self.onmessage = async ({ data }) => {
  const python = await ready;
  python.runPython(RUNNER);
  const run = python.globals.get("_run");
  self.postMessage({ type: "result", payload: JSON.parse(run(data.code, data.function, JSON.stringify(data.tests))) });
  run.destroy();
};
