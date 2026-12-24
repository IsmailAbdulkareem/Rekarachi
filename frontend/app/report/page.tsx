"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import AppShell from "../../components/AppShell";
import { ErrorText, PhotoInput } from "../../components/ui";
import { uploadPhoto, useApi, useLoad } from "../../lib/api";
import type { Area } from "../../lib/format";
import { CATEGORIES, options, PRIORITIES, type ReportDetail } from "../reports/shared";
import WasteMap from "./WasteMap";

type Analysis = { reviewRequired: boolean; suggestion: { visibleReason: string | null; suggestedPriority: string | null } | null };

export default function ReportPage() {
  // Next keeps visited pages mounted, so a sent form is replaced with a fresh one.
  const [sent, setSent] = useState(0);
  return (
    <AppShell role="user" title="Report garbage">
      <ReportForm key={sent} onSent={() => setSent(sent + 1)} />
    </AppShell>
  );
}

function ReportForm({ onSent }: { onSent: () => void }) {
  const api = useApi();
  const router = useRouter();
  const areas = useLoad<Area[]>(api, "/areas");
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [category, setCategory] = useState("");
  const [areaId, setAreaId] = useState("");
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [note, setNote] = useState("");
  const [priority, setPriority] = useState("");
  const [analysed, setAnalysed] = useState(false);
  const [notice, setNotice] = useState("");
  const [locationError, setLocationError] = useState("");
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<"" | "analysis" | "submit">("");
  const uploaded = useRef<{ file: File; id: string } | null>(null);
  const attempt = useRef({ content: "", key: "" });

  async function photoId(photo: File) {
    if (uploaded.current?.file !== photo) uploaded.current = { file: photo, id: await uploadPhoto(api, photo, "report") };
    return uploaded.current.id;
  }

  function pick(nextLat: number, nextLng: number) {
    setLat(nextLat.toFixed(6));
    setLng(nextLng.toFixed(6));
    setLocationError("");
  }

  function locate() {
    if (!navigator.geolocation) return setLocationError("This browser cannot share a location. Tap the map or type it.");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        pick(coords.latitude, coords.longitude);
        setLocating(false);
      },
      () => {
        setLocationError("Your location is not available. Tap the map or type it.");
        setLocating(false);
      },
      { enableHighAccuracy: true, timeout: 15000 },
    );
  }

  async function suggest() {
    if (!file) return;
    setBusy("analysis");
    setNotice("");
    try {
      const result = await api<Analysis>("/analysis", { photoId: await photoId(file), intent: "report", consent: true });
      const { suggestion } = result;
      if (suggestion?.visibleReason && !note.trim()) setNote(suggestion.visibleReason.slice(0, 240));
      setPriority(suggestion?.suggestedPriority ?? "");
      setAnalysed(!!suggestion);
      setNotice(result.reviewRequired || !suggestion
        ? "No suggestion is available. Please fill in the details yourself."
        : "Suggestion added. Check it and correct anything that is wrong.");
    } catch (problem) {
      setNotice(`${(problem as Error).message} You can fill in the details yourself.`);
    }
    setBusy("");
  }

  async function submit() {
    if (!file) return setError("Add a photo of the garbage.");
    setBusy("submit");
    setError("");
    try {
      const body = {
        beforeId: await photoId(file), areaId, lat: Number(lat), lng: Number(lng), note: note.trim(), category,
        ...(priority && { suggestedPriority: priority }),
      };
      const content = JSON.stringify(body);
      if (attempt.current.content !== content) attempt.current = { content, key: crypto.randomUUID() };
      const report = await api<ReportDetail>("/reports", body, attempt.current.key);
      router.push(`/reports/${report.id}`);
      onSent();
    } catch (problem) {
      setError((problem as Error).message);
      setBusy("");
    }
  }

  const located = lat !== "" && lng !== "" && Math.abs(Number(lat)) <= 90 && Math.abs(Number(lng)) <= 180;
  return (
    <form className="panel" onSubmit={(event) => { event.preventDefault(); void submit(); }}>
      <fieldset className="form min-w-0" disabled={!!busy}>
        <legend className="sr-only">Report details</legend>
        <PhotoInput
          label="Photo of the garbage"
          file={file}
          onChange={(next) => {
            setFile(next);
            setConsent(false);
            setAnalysed(false);
            setPriority("");
            setNotice("");
          }}
        />
        {file && (
          <div className="grid gap-3">
            <div className="choices">
              <label>
                <input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
                Send this photo to Google Gemini to suggest details (optional)
              </label>
            </div>
            {consent && <div><button type="button" className="secondary" onClick={suggest}>{busy === "analysis" ? "Checking photo…" : "Suggest details"}</button></div>}
          </div>
        )}
        {notice && <p aria-live="polite" className="notice">{notice}</p>}
        <label className="field">Category
          <select required value={category} onChange={(event) => setCategory(event.target.value)}>
            <option value="">Choose a category</option>
            {options(CATEGORIES)}
          </select>
        </label>
        {analysed && (
          <label className="field">Suggested priority
            <select value={priority} onChange={(event) => setPriority(event.target.value)}>
              <option value="">No suggestion</option>
              {options(PRIORITIES)}
            </select>
          </label>
        )}
        <label className="field">Area
          <select required value={areaId} onChange={(event) => setAreaId(event.target.value)}>
            <option value="">{areas.loading ? "Loading areas…" : "Choose an area"}</option>
            {areas.data?.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
          </select>
        </label>
        {areas.error && <><ErrorText>{areas.error}</ErrorText><div><button type="button" className="secondary" onClick={areas.reload}>Reload areas</button></div></>}
        <div className="grid gap-3">
          <h2>Location</h2>
          <p className="muted">Use your location, tap the map, or type the coordinates. Only you and the cleanup team can see it.</p>
          <div><button type="button" className="secondary" disabled={locating} onClick={locate}>{locating ? "Finding you…" : "Use my location"}</button></div>
          <ErrorText>{locationError}</ErrorText>
          <WasteMap
            label="Tap to set the garbage location"
            circles={located ? [{ lat: Number(lat), lng: Number(lng), radius: 10, color: "#a5310f" }] : []}
            onPick={busy ? undefined : pick}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="field">Latitude<input type="number" step="any" min={-90} max={90} required value={lat} onChange={(event) => setLat(event.target.value)} /></label>
            <label className="field">Longitude<input type="number" step="any" min={-180} max={180} required value={lng} onChange={(event) => setLng(event.target.value)} /></label>
          </div>
        </div>
        <label className="field">Note (optional)
          <textarea rows={3} maxLength={240} value={note} onChange={(event) => setNote(event.target.value)} />
          <span className="muted text-sm font-normal">{note.length}/240</span>
        </label>
        <ErrorText>{error}</ErrorText>
        <button className="primary">{busy === "submit" ? "Sending…" : "Send report"}</button>
      </fieldset>
    </form>
  );
}
