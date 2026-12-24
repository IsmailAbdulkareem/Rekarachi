"use client";

import { type FormEvent, useRef, useState } from "react";
import { ErrorText, Loading, PhotoInput, Status } from "../../components/ui";
import { managementApi, uploadPhoto, useLoad } from "../../lib/api";
import { when } from "../../lib/format";
import { CATEGORIES, Fact, options, Photos, PRIORITIES, reference, type ReportDetail, Timeline } from "../reports/shared";

export default function Detail({ id, onChange }: { id: string; onChange: () => void }) {
  const loaded = useLoad<ReportDetail>(managementApi, `/reports/${id}`);
  const crews = useLoad<{ id: string; name: string }[]>(managementApi, "/crews");
  const [updated, setUpdated] = useState<ReportDetail>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const report = updated && updated.version > (loaded.data?.version ?? -1) ? updated : loaded.data;

  if (!report) return loaded.error
    ? <div className="panel grid gap-4"><ErrorText>{loaded.error}</ErrorText><div><button type="button" className="secondary" onClick={loaded.reload}>Try again</button></div></div>
    : <Loading />;

  async function act(action: string, fields: () => object | Promise<object> = () => ({})) {
    setBusy(true);
    setError("");
    try {
      setUpdated(await managementApi<ReportDetail>(`/reports/${id}/${action}`, { ...(await fields()), version: report!.version }));
    } catch (problem) {
      setError((problem as Error).message);
      loaded.reload();
    }
    onChange();
    setBusy(false);
  }
  const submit = (action: string) => (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    void act(action, () => fields);
  };

  return (
    <div className="grid gap-4">
      <section className="panel">
        <h2>Report {reference(report.id)}</h2>
        <Status value={report.status} />
        <dl className="mt-4 grid gap-4 sm:grid-cols-2">
          <Fact label="Category">{CATEGORIES[report.category] ?? report.category}</Fact>
          <Fact label="Area">{report.areaName}</Fact>
          <Fact label="Private location">
            <a className="underline" target="_blank" rel="noreferrer" href={`https://www.openstreetmap.org/?mlat=${report.lat}&mlon=${report.lng}#map=17/${report.lat}/${report.lng}`}>{report.lat}, {report.lng}</a>
          </Fact>
          <Fact label="Crew">{report.crewName ?? "Not assigned"}</Fact>
          <Fact label="Priority">{PRIORITIES[report.priority]}</Fact>
          <Fact label="Suggested priority">{report.suggestedPriority ? PRIORITIES[report.suggestedPriority] : "None"}</Fact>
          <Fact label="Sent">{when(report.createdAt)}</Fact>
          {report.verifiedAt && <Fact label="Verified">{when(report.verifiedAt)}</Fact>}
          <Fact label="Note">{report.note || "None"}</Fact>
        </dl>
      </section>
      <section className="panel"><h2>Photos</h2><Photos api={managementApi} report={report} /></section>
      <ErrorText>{error || loaded.error}</ErrorText>
      {report.status !== "resolved" && (
        <section className="panel">
          <h2>Actions</h2>
          <fieldset disabled={busy} className="form min-w-0">
            <legend className="sr-only">Report actions</legend>
            <form key={report.version} className="grid gap-3" onSubmit={submit("priority")}>
              <label className="field">Priority<select name="priority" defaultValue={report.priority}>{options(PRIORITIES)}</select></label>
              <div><button className="secondary">Set priority</button></div>
            </form>
            {report.status === "pending" && (
              <form className="grid gap-3" onSubmit={submit("assign")}>
                <label className="field">Crew
                  <select name="crewId" required defaultValue="">
                    <option value="">{crews.loading ? "Loading crews…" : "Choose a crew"}</option>
                    {crews.data?.map((crew) => <option key={crew.id} value={crew.id}>{crew.name}</option>)}
                  </select>
                </label>
                {crews.error && <><ErrorText>{crews.error}</ErrorText><div><button type="button" className="secondary" onClick={crews.reload}>Reload crews</button></div></>}
                <div><button className="primary">Assign crew</button></div>
              </form>
            )}
            {report.status === "assigned" && <div><button type="button" className="primary" onClick={() => act("start")}>Start cleanup</button></div>}
            {report.status === "in_progress" && !report.afterId && <ProofForm onSubmit={(fields) => act("proof", fields)} />}
            {report.status === "in_progress" && report.afterId && (
              <>
                <p className="muted">Compare the two photos above, then verify or reject the proof.</p>
                <div><button type="button" className="primary" onClick={() => act("verify")}>Verify cleanup</button></div>
                <form className="grid gap-3" onSubmit={submit("reject")}>
                  <label className="field">Reason for rejecting<textarea name="reason" rows={2} maxLength={240} required /></label>
                  <div><button className="secondary">Reject proof</button></div>
                </form>
              </>
            )}
          </fieldset>
        </section>
      )}
      <div className="panel"><Timeline events={report.events} /></div>
    </div>
  );
}

function ProofForm({ onSubmit }: { onSubmit: (fields: () => Promise<object>) => void }) {
  const [file, setFile] = useState<File | null>(null);
  const uploaded = useRef<{ file: File; id: string } | null>(null);
  return (
    <form
      className="grid gap-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (!file) return;
        onSubmit(async () => {
          if (uploaded.current?.file !== file) uploaded.current = { file, id: await uploadPhoto(managementApi, file, "proof") };
          return { photoId: uploaded.current.id };
        });
      }}
    >
      <PhotoInput label="Proof photo of the cleaned spot" file={file} onChange={setFile} />
      <div><button className="primary" disabled={!file}>Upload proof</button></div>
    </form>
  );
}
