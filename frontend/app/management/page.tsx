"use client";

import type { AuthChangeEvent, Session } from "@supabase/supabase-js";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Brand } from "../../components/AppShell";
import { ErrorText, Loading } from "../../components/ui";
import { ApiError, managementApi, supabase, useLoad } from "../../lib/api";
import Dashboard from "./Dashboard";

/** /me, with "not a manager" as a result so it is not confused with an outage. */
const checkRole = <T,>(path: string) =>
  managementApi<T>(path).catch((problem) => {
    if (problem instanceof ApiError && problem.status === 403) return { role: "denied" } as T;
    throw problem;
  });

export default function Management() {
  const [userId, setUserId] = useState<string | null>();
  const [error, setError] = useState("");
  useEffect(() => {
    const { data } = supabase().auth.onAuthStateChange((_event: AuthChangeEvent, session: Session | null) => setUserId(session?.user.id ?? null));
    return () => data.subscription.unsubscribe();
  }, []);

  async function signOut() {
    setError("");
    const { error: problem } = await supabase().auth.signOut({ scope: "local" });
    if (problem) setError("Sign out failed. Check your connection and try again.");
  }

  return (
    <div className="shell">
      <header>
        <Brand />
        {userId && <button type="button" className="secondary" onClick={signOut}>Sign out</button>}
      </header>
      <main>
        <h1 className="page-title">Cleanup management</h1>
        <ErrorText>{error}</ErrorText>
        {userId === undefined ? <Loading /> : userId ? <Gate key={userId} signOut={signOut} /> : <SignIn />}
      </main>
    </div>
  );
}

function Gate({ signOut }: { signOut: () => void }) {
  const me = useLoad<{ role: string }>(checkRole, "/me");
  if (me.data?.role === "management") return (
    <>
      <div className="mb-5"><Link className="secondary" href="/hotspots">View hotspots</Link></div>
      <Dashboard />
    </>
  );
  if (me.loading) return <Loading />;
  return (
    <div className="panel grid gap-4">
      {me.data ? <p role="alert" className="error">Access denied</p> : <ErrorText>{me.error}</ErrorText>}
      <div className="flex flex-wrap gap-3">
        {!me.data && <button type="button" className="primary" onClick={me.reload}>Try again</button>}
        <button type="button" className="secondary" onClick={signOut}>Switch account</button>
      </div>
    </div>
  );
}

function SignIn() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <form
      className="panel form"
      onSubmit={async (event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        setBusy(true);
        setError("");
        const { error: problem } = await supabase().auth.signInWithPassword({
          email: String(form.get("email")).trim(),
          password: String(form.get("password")),
        });
        if (problem) setError(problem.status === 400 ? "Email or password is incorrect." : "Sign-in is unavailable. Try again.");
        setBusy(false);
      }}
    >
      <h2>Management sign-in</h2>
      <label className="field">Email<input name="email" type="email" autoComplete="username" required /></label>
      <label className="field">Password<input name="password" type="password" autoComplete="current-password" required /></label>
      <ErrorText>{error}</ErrorText>
      <button className="primary" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
    </form>
  );
}
