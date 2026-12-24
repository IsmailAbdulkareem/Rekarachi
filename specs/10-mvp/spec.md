# ReKarachi MVP contract

Covers guide pages 3-7 and 10-18 in one slice, at the owner's request for a fast complete build. Rule IDs (A, I, R, D, H, V, L, O, P) are those in `ReKarachi-SDD.pdf`.

## Conventions

All paths start with `/v1`. JSON is camelCase. Requests reject unknown fields. Errors are `{code, message, field?}`: 401 session, 403 role, 404 hidden or missing, 409 stale or closed, 413 size, 422 invalid. Decimals are returned as strings (rates and totals two places, kg three places) and accepted as strings. Times are ISO UTC. Creates accept `Idempotency-Key`.

Shared: `GET /me` {role: management|user|kabari|unregistered}; `POST /onboarding` {role, displayName}; `GET /areas` [{id,name,lat,lng}] public; `POST /photos` multipart file + purpose (report|proof|listing) -> {photoId}; `GET /photos/{id}` image bytes; `POST /analysis` {photoId, intent: report|listing, consent: true} -> {reviewRequired, suggestion: {material, visibleReason, suggestedPriority, estimatedCount} | null}, all nullable.

## Cleanup

Report = {id, status: pending|assigned|in_progress|resolved, version, priority, suggestedPriority, category, note, areaId, areaName, lat, lng, beforeId, afterId, crewId, crewName, createdAt, verifiedAt}. Category: household|construction|drain|other. ReportDetail = Report + events [{action, fromStatus, toStatus, note, createdAt}] oldest first. An owner sees afterId only when resolved.

- `POST /reports` user {beforeId, areaId, lat, lng, note, category, suggestedPriority?} -> 201 ReportDetail. beforeId must be the caller's own `report` photo, else 404.
- `GET /reports` user: own, newest first. Management: all, with optional query status, priority, area; high first, then oldest first.
- `GET /reports/{id}` owner or management -> ReportDetail, else 404.
- `POST /reports/{id}/{action}` management, body always has version -> ReportDetail. priority {priority} on any open report; assign {crewId} pending only; start assigned only; proof {photoId} in_progress only, own `proof` photo with a digest different from the original, else 422; reject {reason} in_progress with proof, clears it; verify in_progress with proof. Each success adds 1 to version and one event.
- `GET /crews` management [{id,name}].
- `GET /hotspots` public [{name, lat, lng, count, hotspot}] open reports only, all areas, count descending then name. hotspot is count >= 3.

## Marketplace

Materials: plastic|paper|metal|glass|ewaste|other. Weight modes: estimate|manual|unknown. Only plastic has a sample unit range (25-35 g per item).

Listing = {id, status: open|accepted|weight_proposed|sold, version, material, areaId, areaName, photoId, weightMode, minKg, maxKg, createdAt}. It never includes phone or seller identity.

- `POST /listings` user {photoId, areaId, material, weightMode, itemCount?, weightKg?, phone} -> 201 Listing. estimate needs itemCount and plastic; manual needs weightKg > 0, max three decimals (minKg = maxKg). Phone is a Pakistani mobile, stored as 923XXXXXXXXX. The photo must be the caller's own `listing` photo, else 404.
- `GET /listings` user: own + offerCount. Kabari: open only, optional query area and material, + myRate (string or null).
- `GET /listings/{id}` seller, winning buyer, or any kabari while open; else 404.
- `POST /listings/{id}/offers` kabari {ratePkrPerKg} -> 201 Offer. Duplicate or closed is 409.
- `GET /listings/{id}/offers` seller: all. Kabari: own only. Offer = {id, status: open|accepted|declined, ratePkrPerKg, dealerName, indicativeMin, indicativeMax, createdAt}; indicative values are rate x kg range or null.
- `POST /offers/{id}/accept` seller {version (of listing), contactConsent: true} -> Pickup. Declines the rest, atomically.
- `GET /pickups` kabari: own wins, newest first. `GET /pickups/{listingId}` seller or winner only, else 404.
- Pickup = {listingId, status (of listing), version (of pickup), material, areaName, photoId, agreedRate, proposedKg, proposedTotal, finalTotal, disputeReason, confirmedAt, dealerName, contactPhone (winner only, null for the seller)}.
- `POST /pickups/{listingId}/{action}` -> Pickup. propose: winner {version, kg}, accepted only; dispute: seller {version, reason}, weight_proposed only, clears proposedKg and returns to accepted; confirm: seller {version, kg} matching the proposal, weight_proposed only, sets sold and finalTotal = rate x kg, ROUND_HALF_UP. A participant in the wrong role gets 403. Each success adds 1 to version.

## Out of scope

Payments, fees, wallets, worker logins, notifications, analytics.
