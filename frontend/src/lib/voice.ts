"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

/*
 * Speaking and listening use what the browser offers. This product receives only the text that ends up
 * in the answer field, never sound. Some browsers send the sound to their own maker to recognise it,
 * which the page says before the microphone is used.
 */

interface Heard {
  resultIndex: number;
  results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }>;
}
interface Recogniser {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: Heard) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}
type Maker = new () => Recogniser;

const maker = () => {
  const scope = window as unknown as { SpeechRecognition?: Maker; webkitSpeechRecognition?: Maker };
  return scope.SpeechRecognition ?? scope.webkitSpeechRecognition;
};
const never = () => () => {};
const useSupport = (test: () => boolean) => useSyncExternalStore(never, test, () => false);

const PROBLEMS: Record<string, string> = {
  "not-allowed": "The microphone is not allowed for this page. Allow it in your browser, or type your answer.",
  "service-not-allowed": "This browser does not allow speech recognition here. You can type your answer.",
  "audio-capture": "No microphone was found. You can type your answer.",
  network: "Speech recognition needs a connection and could not reach it. You can type your answer.",
  "language-not-supported": "This browser cannot recognise English speech. You can type your answer.",
};

/** The person's own kind of English when the browser says so, else Indian English. */
const english = () => navigator.languages.find((l) => l.startsWith("en-")) ?? "en-IN";

/** One thing somebody said, as a sentence. */
export function asSentence(text: string) {
  const clean = text.trim().replace(/\s+/g, " ").replace(/\bi\b/g, "I");
  if (!clean) return "";
  return `${clean.charAt(0).toUpperCase()}${clean.slice(1)}${/[.!?]$/.test(clean) ? "" : "."}`;
}

/** Turns speech into text. `onText` gets each finished sentence; `soon` shows what is being recognised right now. */
export function useDictation(onText: (sentence: string) => void) {
  const supported = useSupport(() => Boolean(maker()));
  const [listening, setListening] = useState(false);
  const [soon, setSoon] = useState("");
  const [problem, setProblem] = useState("");
  const recogniser = useRef<Recogniser | null>(null);
  const wanted = useRef(false);
  const deliver = useRef(onText);
  useEffect(() => {
    deliver.current = onText;
  });

  const stop = useCallback(() => {
    wanted.current = false;
    recogniser.current?.stop();
    setListening(false);
  }, []);

  const start = useCallback(() => {
    const Speech = maker();
    if (!Speech || wanted.current) return;
    setProblem("");
    const speech = new Speech();
    speech.lang = english();
    speech.continuous = true;
    speech.interimResults = true;
    speech.onresult = (event) => {
      let unfinished = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        const text = result?.[0]?.transcript ?? "";
        if (result?.isFinal) {
          const sentence = asSentence(text);
          if (sentence) deliver.current(sentence);
        } else unfinished += text;
      }
      setSoon(unfinished.trim());
    };
    speech.onerror = ({ error }) => {
      if (error === "no-speech" || error === "aborted") return;
      wanted.current = false;
      setProblem(PROBLEMS[error] ?? "Speech recognition stopped. You can go on by typing.");
    };
    speech.onend = () => {
      setSoon("");
      // Browsers end after a pause. Thinking is part of answering, so keep listening until the person stops.
      if (wanted.current) {
        try {
          return speech.start();
        } catch {
          wanted.current = false;
        }
      }
      setListening(false);
    };
    recogniser.current = speech;
    wanted.current = true;
    try {
      speech.start();
      setListening(true);
    } catch {
      wanted.current = false;
      setProblem("Speech recognition could not start. You can type your answer.");
    }
  }, []);

  useEffect(
    () => () => {
      wanted.current = false;
      recogniser.current?.abort();
    },
    [],
  );
  return { supported, listening, soon, problem, start, stop };
}

/** Reads text aloud with one of the browser's voices. */
export function useReader() {
  const supported = useSupport(() => "speechSynthesis" in window);
  const [speaking, setSpeaking] = useState(false);
  const stop = useCallback(() => {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setSpeaking(false);
  }, []);
  const read = useCallback((text: string) => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const speech = new SpeechSynthesisUtterance(text);
    const voices = window.speechSynthesis.getVoices().filter((v) => v.lang.startsWith("en"));
    const voice = voices.find((v) => v.lang.replace("_", "-") === english() && v.localService) ?? voices.find((v) => v.localService) ?? voices[0];
    if (voice) speech.voice = voice;
    speech.lang = voice?.lang ?? "en-US";
    speech.rate = 0.98;
    speech.onstart = () => setSpeaking(true);
    speech.onend = speech.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(speech);
  }, []);
  useEffect(() => stop, [stop]);
  return { supported, speaking, read, stop };
}

const KEY = "careerforge-read-aloud";
export function readsAloud() {
  try {
    return localStorage.getItem(KEY) === "yes";
  } catch {
    return false;
  }
}
export function setReadsAloud(on: boolean) {
  try {
    localStorage.setItem(KEY, on ? "yes" : "no");
  } catch {
    // Private windows may refuse storage. The choice then lasts for this page only.
  }
}
