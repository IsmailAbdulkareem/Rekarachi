"use client";

import { useAuth } from "@clerk/nextjs";
import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";
import { useCallback, useEffect, useRef, useState } from "react";

export type Api = <T>(path: string, body?: unknown, key?: string) => Promise<T>;

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public field?: string) {
    super(message);
  }
}

export async function request(token: string | null, path: string, body?: unknown, key?: string) {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.trim().replace(/\/+$/, "");
  if (!base) throw new ApiError(0, "config", "The service address is missing.");
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (key) headers.set("Idempotency-Key", key);
  const form = body instanceof FormData;
  if (body !== undefined && !form) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch(`${base}/v1${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers,
      body: body === undefined ? undefined : form ? body : JSON.stringify(body),
      cache: "no-store",
      signal: AbortSignal.timeout(30000),
    });
  } catch {
    throw new ApiError(0, "network", "Cannot reach the service. Check your connection and try again.");
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new ApiError(response.status, error.code ?? "error", error.message ?? "Something went wrong. Try again.", error.field);
  }
  return response;
}

/** API client for residents and kabaris (Clerk session). */
export function useApi(): Api {
  const { getToken } = useAuth();
  const latest = useRef(getToken);
  useEffect(() => {
    latest.current = getToken;
  }, [getToken]);
  return useCallback(async <T,>(path: string, body?: unknown, key?: string) => {
    const response = await request(await latest.current(), path, body, key);
    return (response.headers.get("content-type")?.startsWith("image/") ? response.blob() : response.json()) as Promise<T>;
  }, []);
}

let client: SupabaseClient | undefined;
export function supabase(): SupabaseClient {
  client ??= createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
  );
  return client;
}

/** API client for the manager (Supabase session). Stable function, not a hook. */
export const managementApi: Api = async <T,>(path: string, body?: unknown, key?: string) => {
  const { data } = await supabase().auth.getSession();
  const response = await request(data.session?.access_token ?? null, path, body, key);
  return (response.headers.get("content-type")?.startsWith("image/") ? response.blob() : response.json()) as Promise<T>;
};

/** Load a GET path. Pass null to wait. reload() refetches and keeps the old data on screen. */
export function useLoad<T>(api: Api, path: string | null) {
  const [state, setState] = useState<{ data?: T; error?: string }>({});
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (path === null) return;
    let active = true;
    api<T>(path).then(
      (data) => active && setState({ data }),
      (error: Error) => active && setState((old) => ({ ...old, error: error.message })),
    );
    return () => {
      active = false;
    };
  }, [api, path, attempt]);
  const reload = useCallback(() => setAttempt((count) => count + 1), []);
  return { ...state, loading: !state.data && !state.error, reload };
}

export async function uploadPhoto(api: Api, file: File, purpose: "report" | "proof" | "listing") {
  const form = new FormData();
  form.set("file", file);
  form.set("purpose", purpose);
  return (await api<{ photoId: string }>("/photos", form)).photoId;
}
