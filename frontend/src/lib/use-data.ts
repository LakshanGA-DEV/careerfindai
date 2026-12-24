"use client";

import { useCallback, useEffect, useSyncExternalStore } from "react";
import { api, ApiError } from "@/lib/api";

interface Entry {
  data?: unknown;
  error?: ApiError;
  loading: boolean;
}

const EMPTY: Entry = { loading: true };
const entries = new Map<string, Entry>();
const listeners = new Map<string, Set<() => void>>();
const running = new Map<string, Promise<void>>();

function publish(path: string, entry: Entry) {
  entries.set(path, entry);
  listeners.get(path)?.forEach((listener) => listener());
}

function load(path: string): Promise<void> {
  const current = running.get(path);
  if (current) return current;
  publish(path, { ...entries.get(path), loading: true });
  const task = api<unknown>(path)
    .then((data) => publish(path, { data, loading: false }))
    .catch((error: unknown) => {
      const problem = error instanceof ApiError ? error : new ApiError("Something went wrong. Please try again.", 0);
      // Keep earlier data on screen when a refresh fails for a temporary reason.
      const keep = problem.status === 401 || problem.status === 404 ? undefined : entries.get(path)?.data;
      publish(path, { data: keep, error: problem, loading: false });
    })
    .finally(() => running.delete(path));
  running.set(path, task);
  return task;
}

/** Read an API path. Shares one request between components and refreshes when a page is opened again. */
export function useData<T>(path: string | null) {
  const subscribe = useCallback(
    (listener: () => void) => {
      if (!path) return () => {};
      const group = listeners.get(path) ?? new Set();
      group.add(listener);
      listeners.set(path, group);
      return () => group.delete(listener);
    },
    [path],
  );
  const entry = useSyncExternalStore(
    subscribe,
    () => (path && entries.get(path)) || EMPTY,
    () => EMPTY,
  );
  useEffect(() => {
    if (path) void load(path);
  }, [path]);
  const reload = useCallback(() => (path ? load(path) : Promise.resolve()), [path]);
  return { data: entry.data as T | undefined, error: entry.error, loading: Boolean(path) && entry.loading, reload };
}

/** Reload every path in use that starts with one of the prefixes, and forget the unused ones. */
export async function refresh(...prefixes: string[]) {
  const matching = [...entries.keys()].filter((path) => prefixes.some((prefix) => path.startsWith(prefix)));
  await Promise.all(matching.map((path) => (listeners.get(path)?.size ? load(path) : (entries.delete(path), undefined))));
}

/** Replace cached data after an action that already returned the new state. */
export function setData(path: string, data: unknown) {
  publish(path, { data, loading: false });
}

/** Drop everything when the signed-in person changes. */
export async function resetData() {
  for (const path of [...entries.keys()]) if (!listeners.get(path)?.size) entries.delete(path);
  await Promise.all([...entries.keys()].map(load));
}
