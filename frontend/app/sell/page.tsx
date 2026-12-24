"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import AppShell from "../../components/AppShell";
import { ErrorText, PhotoInput } from "../../components/ui";
import { uploadPhoto, useApi, useLoad } from "../../lib/api";
import { MATERIALS, type Area } from "../../lib/format";
import type { Listing } from "../kabari/market";

type Analysis = {
  reviewRequired: boolean;
  suggestion: { material: string | null; estimatedCount: number | null } | null;
};

export default function SellPage() {
  // Next keeps visited pages mounted, so a sent form is replaced with a fresh one.
  const [sent, setSent] = useState(0);
  return (
    <AppShell role="user" title="Sell scrap">
      <SellForm key={sent} onSent={() => setSent(sent + 1)} />
    </AppShell>
  );
}

function SellForm({ onSent }: { onSent: () => void }) {
  const api = useApi();
  const router = useRouter();
  const areas = useLoad<Area[]>(api, "/areas");
  const [file, setFile] = useState<File | null>(null);
  const [aiConsent, setAiConsent] = useState(false);
  const [material, setMaterial] = useState("");
  const [areaId, setAreaId] = useState("");
  const [weightMode, setWeightMode] = useState<Listing["weightMode"]>("unknown");
  const [weightKg, setWeightKg] = useState("");
  const [itemCount, setItemCount] = useState("");
  const [countConfirmed, setCountConfirmed] = useState(false);
  const [phone, setPhone] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<"" | "suggest" | "save">("");
  const uploaded = useRef<{ file: File; photoId: string } | null>(null);
  const attempt = useRef({ content: "", key: "" });

  async function photoIdFor(photo: File) {
    if (uploaded.current?.file !== photo) uploaded.current = { file: photo, photoId: await uploadPhoto(api, photo, "listing") };
    return uploaded.current.photoId;
  }

  function chooseMaterial(next: string) {
    setMaterial(next);
    if (next !== "plastic" && weightMode === "estimate") setWeightMode("unknown");
  }

  async function suggest() {
    if (!file) return;
    setBusy("suggest");
    setError("");
    setNotice("");
    try {
      const photoId = await photoIdFor(file);
      const manual = { reviewRequired: true, suggestion: null };
      const { reviewRequired, suggestion } = await api<Analysis>("/analysis", { photoId, intent: "listing", consent: true }).catch(() => manual);
      const found = suggestion?.material && suggestion.material in MATERIALS ? suggestion.material : null;
      const count = suggestion?.estimatedCount;
      if (reviewRequired || (!found && !count)) {
        setNotice("No reliable suggestion for this photo. Please fill in the details yourself.");
      } else {
        if (found) chooseMaterial(found);
        if (count) {
          setItemCount(String(count));
          setCountConfirmed(false);
        }
        setNotice(`Suggested: ${[found && MATERIALS[found], count && `about ${count} items`].filter(Boolean).join(", ")}. Check and correct it below.`);
      }
    } catch (problem) {
      setError((problem as Error).message);
    }
    setBusy("");
  }

  async function save() {
    if (!file) return setError("Add a photo of your scrap.");
    setBusy("save");
    setError("");
    try {
      const body = {
        photoId: await photoIdFor(file),
        areaId,
        material,
        weightMode,
        ...(weightMode === "manual" && { weightKg }),
        ...(weightMode === "estimate" && { itemCount: Number(itemCount) }),
        phone,
      };
      const content = JSON.stringify(body);
      if (attempt.current.content !== content) attempt.current = { content, key: crypto.randomUUID() };
      const listing = await api<Listing>("/listings", body, attempt.current.key);
      router.push(`/listings/${listing.id}`);
      onSent();
    } catch (problem) {
      setError((problem as Error).message);
      setBusy("");
    }
  }

  const count = Number(itemCount);
  return (
    <form
      className="panel max-w-2xl"
      onSubmit={(event) => {
        event.preventDefault();
        save();
      }}
    >
      <fieldset className="form min-w-0" disabled={!!busy}>
        <PhotoInput
          label="Photo of your scrap"
          file={file}
          onChange={(next) => {
            setFile(next);
            setNotice("");
          }}
        />
        <div className="grid gap-3">
          <label className="flex items-start gap-2">
            <input type="checkbox" className="mt-1" checked={aiConsent} onChange={(event) => setAiConsent(event.target.checked)} />
            <span>Optional: I agree to send this photo to an AI service to suggest details.</span>
          </label>
          {aiConsent && (
            <button type="button" className="secondary" disabled={!file} onClick={suggest}>
              {busy === "suggest" ? "Checking photo…" : "Suggest details"}
            </button>
          )}
          <div aria-live="polite">{notice && <p className="notice">{notice}</p>}</div>
        </div>
        <label className="field">
          Material
          <select required value={material} onChange={(event) => chooseMaterial(event.target.value)}>
            <option value="">Choose a material</option>
            {Object.entries(MATERIALS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <label className="field">
          Area
          <select required value={areaId} onChange={(event) => setAreaId(event.target.value)}>
            <option value="">{areas.loading ? "Loading areas…" : "Choose an area"}</option>
            {areas.data?.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
          </select>
        </label>
        {areas.error && (
          <div className="grid gap-2">
            <ErrorText>{areas.error}</ErrorText>
            <button type="button" className="secondary" onClick={areas.reload}>Reload areas</button>
          </div>
        )}
        <fieldset className="choices">
          <legend className="font-semibold">Weight</legend>
          <label><input type="radio" name="weightMode" checked={weightMode === "unknown"} onChange={() => setWeightMode("unknown")} /> I don&apos;t know</label>
          <label><input type="radio" name="weightMode" checked={weightMode === "manual"} onChange={() => setWeightMode("manual")} /> Enter weight</label>
          <label>
            <input type="radio" name="weightMode" disabled={material !== "plastic"} checked={weightMode === "estimate"} onChange={() => setWeightMode("estimate")} />
            Use estimate (plastic only)
          </label>
        </fieldset>
        {weightMode === "manual" && (
          <label className="field">
            Weight (kg)
            <input type="number" inputMode="decimal" min="0.001" step="0.001" required value={weightKg} onChange={(event) => setWeightKg(event.target.value)} />
          </label>
        )}
        {weightMode === "estimate" && (
          <div className="grid gap-3">
            <label className="field">
              Number of items
              <input type="number" inputMode="numeric" min="1" max="10000" step="1" required value={itemCount} onChange={(event) => setItemCount(event.target.value)} />
            </label>
            <label className="flex items-start gap-2">
              <input type="checkbox" className="mt-1" required checked={countConfirmed} onChange={(event) => setCountConfirmed(event.target.checked)} />
              <span>I checked this item count.</span>
            </label>
            <p className="notice">
              {count > 0 && `Estimated ${((count * 25) / 1000).toFixed(3)}–${((count * 35) / 1000).toFixed(3)} kg. `}
              Sample range: 25–35 g per item. Final price depends on measured weight at pickup.
            </p>
          </div>
        )}
        <label className="field">
          Mobile number
          <input type="tel" autoComplete="tel" required placeholder="03XX XXXXXXX" aria-describedby="phone-note" value={phone} onChange={(event) => setPhone(event.target.value)} />
        </label>
        <p id="phone-note" className="muted">Private. Shared only with the buyer you choose.</p>
        <ErrorText>{error}</ErrorText>
        <button className="primary">{busy === "save" ? "Saving…" : "List my scrap"}</button>
      </fieldset>
    </form>
  );
}
