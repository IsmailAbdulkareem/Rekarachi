"use client";

import { useAuth } from "@clerk/nextjs";
import Link from "next/link";
import type { ReactNode } from "react";
import { Loading } from "../components/ui";
import { useApi, useLoad } from "../lib/api";

const KABARI_LINKS = [
  ["/kabari", "Open listings", "Browse scrap for sale and offer a rate per kilogram."],
  ["/kabari/pickups", "My pickups", "Contact sellers and confirm the measured weight."],
  ["/hotspots", "Hotspots", "See which areas have the most open waste reports."],
];

/** Front page services. Kabaris see their own links, everyone else sees the resident cards in children. */
export default function RoleHome({ children }: { children: ReactNode }) {
  const { isSignedIn } = useAuth();
  const me = useLoad<{ role: string }>(useApi(), isSignedIn ? "/me" : null);
  if (isSignedIn && me.loading) return <Loading />;
  if (!isSignedIn || me.data?.role !== "kabari") return children;
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {KABARI_LINKS.map(([href, name, text]) => (
        <Link key={href} href={href} className="panel link-panel">
          <h3>{name}</h3>
          <p className="muted">{text}</p>
        </Link>
      ))}
    </div>
  );
}
