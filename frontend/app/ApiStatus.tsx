"use client";

import { useEffect, useState } from "react";
import { checkHealth, ConfigurationError } from "../lib/health";

const messages = {
  loading: "Checking connection…",
  online: "Service connected",
  offline: "Service offline",
  config: "Service address missing",
};

export default function ApiStatus() {
  const [state, setState] = useState<keyof typeof messages>("loading");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    checkHealth({ signal }).then(
      () => {
        if (!signal.aborted) setState("online");
      },
      (error: unknown) => {
        if (!signal.aborted) {
          setState(error instanceof ConfigurationError ? "config" : "offline");
        }
      },
    );
    return () => controller.abort();
  }, [attempt]);

  return (
    <div className="connection">
      <span role="status" data-state={state}>{messages[state]}</span>
      <button
        type="button"
        aria-label={state === "online" ? "Check connection again" : "Retry connection"}
        aria-disabled={state === "loading"}
        onClick={() => {
          if (state === "loading") return;
          setState("loading");
          setAttempt((count) => count + 1);
        }}
      >
        <svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24">
          <path d="M20 4v6h-6M20 10a8.4 8.4 0 1 0-.7 6" />
        </svg>
        {(state === "offline" || state === "config") && "Retry"}
      </button>
    </div>
  );
}
