"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import AppShell from "../../../../components/AppShell";
import { ErrorText, Loading, Photo, Status } from "../../../../components/ui";
import { useApi, useLoad } from "../../../../lib/api";
import { MATERIALS, pkr, weight } from "../../../../lib/format";
import { Facts, Receipt, useAction, type Pickup } from "../../market";

export default function PickupDetail() {
  return (
    <AppShell role="kabari" title="Pickup">
      <Detail />
    </AppShell>
  );
}

function Detail() {
  const { id } = useParams<{ id: string }>();
  const api = useApi();
  const { data: pickup, error: loadError, loading, reload } = useLoad<Pickup>(api, `/pickups/${id}`);
  const { busy, error, run, refresh } = useAction(reload);
  const [kg, setKg] = useState("");

  return (
    <div className="grid max-w-2xl gap-5">
      <div><button type="button" className="secondary" disabled={busy} onClick={refresh}>Refresh</button></div>
      <ErrorText>{error || loadError}</ErrorText>
      {loading && <Loading />}
      {pickup && (
        <>
          <section className="panel grid gap-4">
            <Photo api={api} id={pickup.photoId} alt={`${MATERIALS[pickup.material] ?? pickup.material} to collect`} />
            <div><Status value={pickup.status} /></div>
            <Facts
              rows={[
                ["Material", MATERIALS[pickup.material] ?? pickup.material],
                ["Area", pickup.areaName],
                ["Agreed rate", `${pkr(pickup.agreedRate)} per kg`],
              ]}
            />
            {pickup.contactPhone && (
              <a className="primary" href={`https://wa.me/${pickup.contactPhone}`} target="_blank" rel="noopener noreferrer">
                Message seller on WhatsApp
              </a>
            )}
          </section>

          {pickup.status === "accepted" && (
            <form
              className="panel form"
              onSubmit={(event) => {
                event.preventDefault();
                run(() => api(`/pickups/${id}/propose`, { version: pickup.version, kg }));
              }}
            >
              <h2>Measured weight</h2>
              {pickup.disputeReason && <p className="notice">The seller disputed the last weight: {pickup.disputeReason}</p>}
              <label className="field">
                Weight at pickup (kg)
                <input type="number" inputMode="decimal" min="0.001" step="0.001" required value={kg} onChange={(event) => setKg(event.target.value)} />
              </label>
              <button className="primary" disabled={busy}>{busy ? "Sending…" : "Send weight to seller"}</button>
            </form>
          )}

          {pickup.status === "weight_proposed" && (
            <section className="panel grid gap-3">
              <h2>Waiting for the seller</h2>
              <Facts
                rows={[
                  ["Proposed weight", weight(pickup.proposedKg, pickup.proposedKg)],
                  ["Proposed total", pickup.proposedTotal ? pkr(pickup.proposedTotal) : "Not available"],
                ]}
              />
              <p className="muted">The seller must confirm or dispute this weight. Refresh to check.</p>
            </section>
          )}

          {pickup.status === "sold" && <Receipt pickup={pickup} />}
        </>
      )}
    </div>
  );
}
