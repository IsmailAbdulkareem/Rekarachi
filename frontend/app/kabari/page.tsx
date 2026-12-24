"use client";

import { useState } from "react";
import AppShell from "../../components/AppShell";
import { Empty, ErrorText, Loading, Photo } from "../../components/ui";
import { useApi, useLoad } from "../../lib/api";
import { MATERIALS, pkr, weight, when, type Area } from "../../lib/format";
import { useAction, type Listing } from "./market";

export default function KabariPage() {
  return (
    <AppShell role="kabari" title="Open listings">
      <OpenListings />
    </AppShell>
  );
}

function OpenListings() {
  const api = useApi();
  const [area, setArea] = useState("");
  const [material, setMaterial] = useState("");
  const query = new URLSearchParams();
  if (area) query.set("area", area);
  if (material) query.set("material", material);
  const areas = useLoad<Area[]>(api, "/areas");
  const listings = useLoad<Listing[]>(api, query.size ? `/listings?${query}` : "/listings");
  const { busy, error, run, refresh } = useAction(listings.reload);

  return (
    <div className="grid gap-5">
      <div className="grid items-end gap-3 sm:grid-cols-3">
        <label className="field">
          Area
          <select value={area} onChange={(event) => setArea(event.target.value)}>
            <option value="">All areas</option>
            {areas.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </label>
        <label className="field">
          Material
          <select value={material} onChange={(event) => setMaterial(event.target.value)}>
            <option value="">All materials</option>
            {Object.entries(MATERIALS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <button type="button" className="secondary" disabled={busy} onClick={refresh}>Refresh</button>
      </div>
      <ErrorText>{areas.error}</ErrorText>
      <ErrorText>{error || listings.error}</ErrorText>
      {listings.loading && <Loading />}
      {listings.data?.length === 0 && <Empty>No open listings match these filters.</Empty>}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {listings.data?.map((listing) => (
          <li key={listing.id} className="panel grid content-start gap-3">
            <Photo api={api} id={listing.photoId} alt={`${MATERIALS[listing.material] ?? listing.material} for sale`} />
            <div>
              <h2>{MATERIALS[listing.material] ?? listing.material}</h2>
              <p className="muted">{listing.areaName} · {when(listing.createdAt)}</p>
              <p className="font-semibold">
                {weight(listing.minKg, listing.maxKg)}
                {listing.weightMode === "estimate" && " (sample estimate)"}
              </p>
            </div>
            {listing.myRate ? (
              <p className="notice">Your offer: {pkr(listing.myRate)} per kg</p>
            ) : (
              <OfferForm
                busy={busy}
                onOffer={(ratePkrPerKg) => run(() => api(`/listings/${listing.id}/offers`, { ratePkrPerKg }))}
              />
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function OfferForm({ busy, onOffer }: { busy: boolean; onOffer: (rate: string) => void }) {
  const [rate, setRate] = useState("");
  return (
    <form
      className="form"
      onSubmit={(event) => {
        event.preventDefault();
        onOffer(rate);
      }}
    >
      <label className="field">
        Your rate (PKR per kg)
        <input type="number" inputMode="decimal" min="0.01" step="0.01" required value={rate} onChange={(event) => setRate(event.target.value)} />
      </label>
      <button className="primary" disabled={busy}>{busy ? "Sending…" : "Send offer"}</button>
    </form>
  );
}
