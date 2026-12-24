import type { CodeProblem } from "@/lib/types";

export interface RunResult {
  error: string;
  results: { passed: boolean; actual: string; error: string }[];
  output: string;
}

const LOAD_LIMIT = 60_000;
const RUN_LIMIT = 8_000;

/** Runs code in a throwaway worker. A loop that never ends is stopped by ending the worker. */
export function runInSandbox(code: string, problem: CodeProblem): Promise<RunResult> {
  return new Promise((resolve) => {
    const worker = new Worker("/sandbox-worker.mjs", { type: "module" });
    const finish = (result: RunResult) => {
      clearTimeout(timer);
      worker.terminate();
      resolve(result);
    };
    const problemResult = (error: string): RunResult => ({ error, results: [], output: "" });
    let timer = setTimeout(() => finish(problemResult("The Python runtime took too long to load. Check your connection and try again.")), LOAD_LIMIT);
    worker.onerror = () => finish(problemResult("This browser could not start the Python runtime."));
    worker.onmessage = ({ data }: MessageEvent<{ type: string; payload: RunResult }>) => {
      if (data.type === "ready") {
        clearTimeout(timer);
        timer = setTimeout(() => finish(problemResult("Stopped after 8 seconds. Look for a loop that never ends, or a slower approach than needed.")), RUN_LIMIT);
        worker.postMessage({ code, function: problem.function, tests: problem.tests });
      } else if (data.type === "failed") {
        finish(problemResult("This browser could not start the Python runtime."));
      } else {
        finish(data.payload);
      }
    };
  });
}
