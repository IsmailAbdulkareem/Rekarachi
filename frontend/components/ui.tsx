"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Api } from "../lib/api";
import { STATUS } from "../lib/format";

export function Status({ value }: { value: string }) {
  return <span className={`badge badge-${value}`}>{STATUS[value] ?? value}</span>;
}

/** Announced error. Renders nothing without a message. */
export function ErrorText({ children }: { children?: string | null }) {
  return children ? <p role="alert" className="error">{children}</p> : null;
}

export function Loading() {
  return <p className="muted" aria-live="polite">Loading…</p>;
}

export function Empty({ children, href, action }: { children: string; href?: string; action?: string }) {
  return (
    <div className="panel text-center">
      <p className="muted">{children}</p>
      {href && <Link className="primary mt-4" href={href}>{action}</Link>}
    </div>
  );
}

/** A private photo, fetched with the caller's session. */
export function Photo({ api, id, alt }: { api: Api; id: string; alt: string }) {
  const [state, setState] = useState<{ id: string; url?: string } | null>(null);
  useEffect(() => {
    let url: string | undefined;
    let active = true;
    api<Blob>(`/photos/${id}`).then(
      (blob) => {
        if (!active) return;
        url = URL.createObjectURL(blob);
        setState({ id, url });
      },
      () => active && setState({ id }),
    );
    return () => {
      active = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [api, id]);
  const url = state?.id === id ? state.url : undefined;
  // eslint-disable-next-line @next/next/no-img-element -- private blob URL, next/image cannot load it
  if (url) return <img className="photo" src={url} alt={alt} />;
  return <div className="photo grid place-items-center muted">{state?.id === id ? "Photo unavailable" : "Loading photo…"}</div>;
}

/** Labelled file input with preview and the 3 MiB check. */
export function PhotoInput({ label, file, onChange }: { label: string; file: File | null; onChange: (file: File | null) => void }) {
  const [error, setError] = useState("");
  const [preview, setPreview] = useState<string>();
  return (
    <div className="field">
      <label>
        {label}
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={(event) => {
            const next = event.target.files?.[0] ?? null;
            const tooLarge = !!next && next.size > 3 * 1024 * 1024;
            setError(tooLarge ? "Photos must be 3 MiB or smaller." : "");
            if (preview) URL.revokeObjectURL(preview);
            setPreview(next && !tooLarge ? URL.createObjectURL(next) : undefined);
            onChange(tooLarge ? null : next);
          }}
        />
      </label>
      <ErrorText>{error}</ErrorText>
      {/* eslint-disable-next-line @next/next/no-img-element -- local preview */}
      {file && preview && <img className="photo" src={preview} alt="Selected photo preview" />}
    </div>
  );
}
