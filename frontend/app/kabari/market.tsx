"use client";

import { useState, type ReactNode } from "react";
import { MATERIALS, pkr, weight, when } from "../../lib/format";

export type Listing = {
  id: string;
  status: "open" | "accepted" | "weight_proposed" | "sold";
  version: number;
  material: string;
  areaId: string;
  areaName: string;
  photoId: string;
  weightMode: "estimate" | "manual" | "unknown";
  minKg: string | null;
  maxKg: string | null;
  createdAt: string;
  offerCount?: number;
  myRate?: string | null;
};

export type Offer = {
  id: string;
  status: "open" | "accepted" | "declined";
  ratePkrPerKg: string;
  dealerName: string;
  indicativeMin: string | null;
  indicativeMax: string | null;
  createdAt: string;
};

export type Pickup = {
  listingId: string;
  status: Listing["status"];
  version: number;
  material: string;
  areaName: string;
  photoId: string;
  agreedRate: string;
  proposedKg: string | null;
  proposedTotal: string | null;
  finalTotal: string | null;
  disputeReason: string | null;
  confirmedAt: string | null;
  dealerName: string;
  contactPhone: string | null;
};

/** Runs one change at a time and reloads afterwards, so a 409 shows its message beside fresh data. */
export function useAction(reload: () => void) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const run = async (work: () => Promise<unknown>) => {
    setBusy(true);
    setError("");
    try {
      await work();
    } catch (problem) {
      setError((problem as Error).message);
    }
    reload();
    setBusy(false);
  };
  const refresh = () => {
    setError("");
    reload();
  };
  return { busy, error, run, refresh };
}

export function Facts({ rows }: { rows: [string, ReactNode][] }) {
  return (
    <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
      {rows.map(([name, value]) => (
        <div key={name} className="contents">
          <dt className="muted">{name}</dt>
          <dd className="font-semibold">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Receipt({ pickup }: { pickup: Pickup }) {
  return (
    <section className="panel grid gap-3" aria-label="Receipt">
      <h2>Receipt</h2>
      <Facts
        rows={[
          ["Material", MATERIALS[pickup.material] ?? pickup.material],
          ["Dealer", pickup.dealerName],
          ["Agreed rate", `${pkr(pickup.agreedRate)} per kg`],
          ["Measured weight", weight(pickup.proposedKg, pickup.proposedKg)],
          ["Final total", pickup.finalTotal ? pkr(pickup.finalTotal) : "Not available"],
          ["Confirmed", pickup.confirmedAt ? when(pickup.confirmedAt) : "Not available"],
        ]}
      />
      <p className="notice">Payment happens directly between you at pickup. No platform fee.</p>
    </section>
  );
}
