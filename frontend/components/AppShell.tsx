"use client";

import { SignInButton, SignUpButton, UserButton, useAuth, useUser } from "@clerk/nextjs";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { useApi, useLoad } from "../lib/api";
import { ErrorText, Loading } from "./ui";

type Role = "user" | "kabari";
const HOME = { user: "/home", kabari: "/kabari" };
const LINKS: Record<Role, [string, string][]> = {
  user: [["/home", "Home"], ["/report", "Report garbage"], ["/my-reports", "My reports"], ["/sell", "Sell scrap"], ["/my-listings", "My listings"], ["/hotspots", "Hotspots"]],
  kabari: [["/kabari", "Open listings"], ["/kabari/pickups", "My pickups"], ["/hotspots", "Hotspots"]],
};

export function Brand() {
  return (
    <Link href="/" className="brand">
      <Image src="/mark.svg" alt="" width={42} height={42} />
      ReKarachi
    </Link>
  );
}

/** Page frame for residents and kabaris. Children render only after the API confirms the role. */
export default function AppShell({ role, title, children }: { role: Role; title: string; children: ReactNode }) {
  const path = usePathname();
  const { isLoaded, isSignedIn } = useAuth();
  const api = useApi();
  const me = useLoad<{ role: string }>(api, isSignedIn ? "/me" : null);
  const actual = me.data?.role;

  let content: ReactNode;
  if (!isLoaded) content = <Loading />;
  else if (!isSignedIn)
    content = (
      <div className="panel">
        <p>Sign in to continue. New accounts are free.</p>
        <div className="mt-4 flex gap-3">
          <SignInButton mode="modal"><button type="button" className="primary">Sign in</button></SignInButton>
          <SignUpButton mode="modal"><button type="button" className="secondary">Create account</button></SignUpButton>
        </div>
      </div>
    );
  else if (me.error) content = <><ErrorText>{me.error}</ErrorText><button type="button" className="secondary" onClick={me.reload}>Try again</button></>;
  else if (!actual) content = <Loading />;
  else if (actual === "unregistered") content = <Onboarding role={role} onDone={me.reload} />;
  else if (actual !== role)
    content = (
      <div className="panel">
        <p>This page is for {role === "user" ? "residents" : "kabari dealers"}. Your account is registered as {actual === "user" ? "a resident" : "a kabari dealer"}.</p>
        <Link className="primary mt-4" href={HOME[actual as Role] ?? "/"}>Go to my home</Link>
      </div>
    );
  else content = children;

  return (
    <div className="shell">
      <header>
        <Brand />
        {isSignedIn && <UserButton />}
      </header>
      {actual === role && (
        <nav aria-label="Main" className="tabs">
          {LINKS[role].map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{label}</Link>
          ))}
        </nav>
      )}
      <main>
        <h1 className="page-title">{title}</h1>
        {content}
      </main>
    </div>
  );
}

function Onboarding({ role: initial, onDone }: { role: Role; onDone: () => void }) {
  const api = useApi();
  const { user } = useUser();
  const [role, setRole] = useState<Role>(initial);
  const [name, setName] = useState(user?.fullName ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <form
      className="panel form"
      onSubmit={async (event) => {
        event.preventDefault();
        setBusy(true);
        setError("");
        try {
          await api("/onboarding", { role, displayName: name });
          onDone();
        } catch (problem) {
          setError((problem as Error).message);
          setBusy(false);
        }
      }}
    >
      <h2>Choose your account type</h2>
      <p className="muted">This choice is permanent for this account.</p>
      <fieldset className="choices">
        <legend className="sr-only">Account type</legend>
        <label><input type="radio" name="role" checked={role === "user"} onChange={() => setRole("user")} /> Resident</label>
        <label><input type="radio" name="role" checked={role === "kabari"} onChange={() => setRole("kabari")} /> Kabari dealer</label>
      </fieldset>
      <label className="field">Display name<input required maxLength={60} value={name} onChange={(event) => setName(event.target.value)} /></label>
      <ErrorText>{error}</ErrorText>
      <button className="primary" disabled={busy}>{busy ? "Saving…" : "Continue"}</button>
    </form>
  );
}
