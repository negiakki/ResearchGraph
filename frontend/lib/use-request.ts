"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./api";

type RequestState<T> =
  | { status: "idle" | "loading" }
  | { status: "success"; data: T }
  | { status: "error"; error: ApiError };

export function useRequest<T>() {
  const [state, setState] = useState<RequestState<T>>({ status: "idle" });
  const active = useRef<{ key: string; controller: AbortController } | null>(null);

  const reset = useCallback(() => {
    active.current?.controller.abort();
    active.current = null;
    setState({ status: "idle" });
  }, []);

  useEffect(() => () => {
    active.current?.controller.abort();
    active.current = null;
  }, []);

  const run = useCallback(async (key: string, load: (signal: AbortSignal) => Promise<T>) => {
    if (active.current?.key === key) return;
    active.current?.controller.abort();
    const controller = new AbortController();
    active.current = { key, controller };
    setState({ status: "loading" });
    try {
      const data = await load(controller.signal);
      if (!controller.signal.aborted) setState({ status: "success", data });
    } catch (error) {
      if (!controller.signal.aborted) {
        setState({ status: "error", error: error instanceof ApiError ? error : new ApiError("Something went wrong. Try again.", 0) });
      }
    } finally {
      if (active.current?.controller === controller) active.current = null;
    }
  }, []);

  return { state, run, reset };
}
