"use client";

import Link from "next/link";
import AppShell from "../../components/AppShell";
import { Empty, ErrorText, Loading, Status } from "../../components/ui";
import { useApi, useLoad } from "../../lib/api";
import { MATERIALS, weight, when } from "../../lib/format";
import type { Listing } from "../kabari/market";

export default function MyListingsPage() {
  return (
    <AppShell role="user" title="My listings">
      <MyListings />
    </AppShell>
  );
}

function MyListings() {
  const { data, error, loading, reload } = useLoad<Listing[]>(useApi(), "/listings");
  return (
    <div className="grid gap-5">
      <div><button type="button" className="secondary" onClick={reload}>Refresh</button></div>
      <ErrorText>{error}</ErrorText>
      {loading && <Loading />}
      {data?.length === 0 && <Empty href="/sell" action="Sell scrap">You have no listings yet.</Empty>}
      <ul className="grid gap-3">
        {data?.map((listing) => (
          <li key={listing.id}>
            <Link className="panel link-panel flex flex-wrap items-center justify-between gap-3" href={`/listings/${listing.id}`}>
              <span>
                <strong>{MATERIALS[listing.material] ?? listing.material}</strong>
                <span className="muted block">{listing.areaName} · {weight(listing.minKg, listing.maxKg)} · {when(listing.createdAt)}</span>
                <span className="block">{listing.offerCount ?? 0} {listing.offerCount === 1 ? "offer" : "offers"}</span>
              </span>
              <Status value={listing.status} />
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
