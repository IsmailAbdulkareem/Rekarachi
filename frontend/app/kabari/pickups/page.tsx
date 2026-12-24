"use client";

import Link from "next/link";
import AppShell from "../../../components/AppShell";
import { Empty, ErrorText, Loading, Status } from "../../../components/ui";
import { useApi, useLoad } from "../../../lib/api";
import { MATERIALS, pkr } from "../../../lib/format";
import type { Pickup } from "../market";

export default function PickupsPage() {
  return (
    <AppShell role="kabari" title="My pickups">
      <Pickups />
    </AppShell>
  );
}

function Pickups() {
  const { data, error, loading, reload } = useLoad<Pickup[]>(useApi(), "/pickups");
  return (
    <div className="grid gap-5">
      <div><button type="button" className="secondary" onClick={reload}>Refresh</button></div>
      <ErrorText>{error}</ErrorText>
      {loading && <Loading />}
      {data?.length === 0 && <Empty href="/kabari" action="See open listings">No accepted pickups yet.</Empty>}
      <PickupList title="Accepted" pickups={data?.filter((pickup) => pickup.status !== "sold")} />
      <PickupList title="History" pickups={data?.filter((pickup) => pickup.status === "sold")} />
    </div>
  );
}

function PickupList({ title, pickups }: { title: string; pickups?: Pickup[] }) {
  if (!pickups?.length) return null;
  return (
    <section>
      <h2>{title}</h2>
      <ul className="grid gap-3">
        {pickups.map((pickup) => (
          <li key={pickup.listingId}>
            <Link className="panel link-panel flex flex-wrap items-center justify-between gap-3" href={`/kabari/pickups/${pickup.listingId}`}>
              <span>
                <strong>{MATERIALS[pickup.material] ?? pickup.material}</strong>
                <span className="muted block">
                  {pickup.areaName} · {pickup.finalTotal ? pkr(pickup.finalTotal) : `${pkr(pickup.agreedRate)} per kg`}
                </span>
              </span>
              <Status value={pickup.status} />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
