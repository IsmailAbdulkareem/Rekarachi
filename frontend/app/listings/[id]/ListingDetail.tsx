"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import AppShell from "../../../components/AppShell";
import { Empty, ErrorText, Loading, Photo, Status } from "../../../components/ui";
import { useApi, useLoad } from "../../../lib/api";
import { MATERIALS, pkr, weight, when } from "../../../lib/format";
import { Facts, Receipt, useAction, type Listing, type Offer, type Pickup } from "../../kabari/market";

export default function ListingDetail() {
  return (
    <AppShell role="user" title="Listing">
      <Detail />
    </AppShell>
  );
}

function Detail() {
  const { id } = useParams<{ id: string }>();
  const api = useApi();
  const listing = useLoad<Listing>(api, `/listings/${id}`);
  const offers = useLoad<Offer[]>(api, `/listings/${id}/offers`);
  const item = listing.data;
  const accepted = !!item && item.status !== "open";
  const pickup = useLoad<Pickup>(api, accepted ? `/pickups/${id}` : null);
  const { busy, error, run, refresh } = useAction(() => {
    listing.reload();
    offers.reload();
    pickup.reload();
  });
  const [chosen, setChosen] = useState("");
  const [consent, setConsent] = useState(false);
  const [reason, setReason] = useState("");
  const deal = pickup.data;

  return (
    <div className="grid max-w-2xl gap-5">
      <div><button type="button" className="secondary" disabled={busy} onClick={refresh}>Refresh</button></div>
      <ErrorText>{error || listing.error}</ErrorText>
      {listing.loading && <Loading />}
      {item && (
        <section className="panel grid gap-4">
          <Photo api={api} id={item.photoId} alt={`Your ${MATERIALS[item.material] ?? item.material} listing`} />
          <div><Status value={item.status} /></div>
          <Facts
            rows={[
              ["Material", MATERIALS[item.material] ?? item.material],
              ["Area", item.areaName],
              ["Weight", weight(item.minKg, item.maxKg)],
              ["Listed", when(item.createdAt)],
            ]}
          />
          {item.weightMode === "estimate" && item.status !== "sold" && (
            <p className="notice">Weight is a sample estimate. Final price depends on measured weight at pickup.</p>
          )}
        </section>
      )}

      {accepted && <ErrorText>{pickup.error}</ErrorText>}
      {accepted && pickup.loading && <Loading />}
      {deal?.status === "sold" && <Receipt pickup={deal} />}
      {deal && deal.status !== "sold" && (
        <section className="panel grid gap-4">
          <h2>Pickup</h2>
          <Facts
            rows={[
              ["Dealer", deal.dealerName],
              ["Agreed rate", `${pkr(deal.agreedRate)} per kg`],
              ["Proposed weight", deal.proposedKg ? weight(deal.proposedKg, deal.proposedKg) : "Not measured yet"],
              ["Proposed total", deal.proposedTotal ? pkr(deal.proposedTotal) : "Not measured yet"],
            ]}
          />
          {deal.status === "accepted" && (
            <p className="muted">
              {deal.disputeReason ? `You disputed the weight: ${deal.disputeReason}. ` : ""}
              The dealer will message you on WhatsApp, then enter the measured weight.
            </p>
          )}
          {deal.status === "weight_proposed" && deal.proposedKg && (
            <>
              <button
                type="button"
                className="primary"
                disabled={busy}
                onClick={() => run(() => api(`/pickups/${id}/confirm`, { version: deal.version, kg: deal.proposedKg }))}
              >
                Confirm {weight(deal.proposedKg, deal.proposedKg)}
              </button>
              <form
                className="form"
                onSubmit={(event) => {
                  event.preventDefault();
                  run(() => api(`/pickups/${id}/dispute`, { version: deal.version, reason }));
                }}
              >
                <label className="field">
                  Weight is wrong? Give a reason
                  <textarea required maxLength={240} value={reason} onChange={(event) => setReason(event.target.value)} />
                </label>
                <button className="secondary" disabled={busy}>Dispute weight</button>
              </form>
            </>
          )}
        </section>
      )}

      {item && (
        <section className="grid gap-3">
          <h2>Offers</h2>
          <ErrorText>{offers.error}</ErrorText>
          {offers.loading && <Loading />}
          {offers.data?.length === 0 && <Empty>No offers yet. Refresh to check again.</Empty>}
          {offers.data?.map((offer) => (
            <div key={offer.id} className="panel grid gap-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3>{offer.dealerName}</h3>
                <Status value={offer.status} />
              </div>
              <Facts
                rows={[
                  ["Rate", `${pkr(offer.ratePkrPerKg)} per kg`],
                  ["Indicative total", indicative(offer)],
                ]}
              />
              {item.status === "open" && offer.status === "open" && chosen !== offer.id && (
                <button
                  type="button"
                  className="secondary"
                  disabled={busy}
                  onClick={() => {
                    setChosen(offer.id);
                    setConsent(false);
                  }}
                >
                  Choose this offer
                </button>
              )}
              {item.status === "open" && offer.status === "open" && chosen === offer.id && (
                <form
                  className="form"
                  onSubmit={(event) => {
                    event.preventDefault();
                    run(() => api(`/offers/${offer.id}/accept`, { version: item.version, contactConsent: true }));
                  }}
                >
                  <label className="flex items-start gap-2">
                    <input type="checkbox" className="mt-1" required checked={consent} onChange={(event) => setConsent(event.target.checked)} />
                    <span>I agree to share my mobile number with {offer.dealerName}. All other offers will be declined.</span>
                  </label>
                  <div className="flex flex-wrap gap-3">
                    <button className="primary" disabled={busy || !consent}>{busy ? "Accepting…" : "Confirm and accept"}</button>
                    <button type="button" className="secondary" disabled={busy} onClick={() => setChosen("")}>Cancel</button>
                  </div>
                </form>
              )}
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

function indicative({ indicativeMin: min, indicativeMax: max }: Offer) {
  if (!min) return "Known after weighing";
  return !max || min === max ? pkr(min) : `${pkr(min)} to ${pkr(max)}`;
}
