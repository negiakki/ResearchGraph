"use client";

import { useEffect, useState } from "react";

const apiBaseUrl = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000")
  .replace(/\/+$/, "");

type Status = "connecting" | "connected" | "unavailable";

const messages: Record<Status, string> = {
  connecting: "Checking backend connection…",
  connected: "Backend connected",
  unavailable: "Backend unavailable",
};

export function BackendStatus() {
  const [status, setStatus] = useState<Status>("connecting");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 5000);
    let active = true;

    async function checkHealth() {
      try {
        const response = await fetch(`${apiBaseUrl}/health`, {
          cache: "no-store",
          signal: controller.signal,
        });
        const health = response.ok ? await response.json() : null;
        if (active) {
          setStatus(
            health?.status === "ok" && health.service === "ResearchGraph"
              ? "connected"
              : "unavailable",
          );
        }
      } catch {
        if (active) setStatus("unavailable");
      } finally {
        window.clearTimeout(timeout);
      }
    }

    void checkHealth();

    return () => {
      active = false;
      window.clearTimeout(timeout);
      controller.abort();
    };
  }, [attempt]);

  return (
    <div className="flex flex-wrap items-center gap-3 text-sm">
      <p role="status" className="flex items-center gap-2 font-medium">
        <span
          aria-hidden="true"
          className={`size-2 rounded-full ${status === "connected" ? "bg-emerald-700" : "bg-stone-500"}`}
        />
        {messages[status]}
      </p>
      {status === "unavailable" && (
        <button
          type="button"
          className="cursor-pointer rounded px-2 py-1 text-emerald-800 underline underline-offset-4 focus-visible:outline-2"
          onClick={() => {
            setStatus("connecting");
            setAttempt((previous) => previous + 1);
          }}
        >
          Retry
        </button>
      )}
    </div>
  );
}
