"use client";

import { useSyncExternalStore } from "react";

const KEY = "careerforge-calm";
const listeners = new Set<() => void>();

function read(): boolean {
  try {
    const choice = localStorage.getItem(KEY);
    if (choice) return choice === "on";
  } catch {
    // Storage can be blocked. The device setting is used then.
  }
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function setCalm(on: boolean) {
  try {
    localStorage.setItem(KEY, on ? "on" : "off");
  } catch {
    // The choice then lasts until the page is closed.
  }
  document.documentElement.dataset.motion = on ? "calm" : "full";
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void) {
  const query = window.matchMedia("(prefers-reduced-motion: reduce)");
  listeners.add(listener);
  query.addEventListener("change", listener);
  return () => {
    listeners.delete(listener);
    query.removeEventListener("change", listener);
  };
}

/** True when the person wants little motion, through the switch in the app or their device setting. */
export function useCalm(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => (document.documentElement.dataset.motion ? document.documentElement.dataset.motion === "calm" : read()),
    () => false,
  );
}

export const startCalm = () => {
  document.documentElement.dataset.motion = read() ? "calm" : "full";
  listeners.forEach((listener) => listener());
};
