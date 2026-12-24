"use client";

import { useParams } from "next/navigation";
import AppShell from "../../../components/AppShell";
import { ErrorText, Loading, Status } from "../../../components/ui";
import { useApi, useLoad } from "../../../lib/api";
import { when } from "../../../lib/format";
import { CATEGORIES, Fact, Photos, reference, type ReportDetail, Timeline } from "../shared";

export default function ReportView() {
  const { id } = useParams<{ id: string }>();
  return <AppShell role="user" title="Your report"><Detail key={id} id={id} /></AppShell>;
}

function Detail({ id }: { id: string }) {
  const api = useApi();
  const { data: report, error, loading, reload } = useLoad<ReportDetail>(api, `/reports/${id}`);
  return (
    <div className="grid gap-4">
      <div><button type="button" className="secondary" onClick={reload}>Refresh</button></div>
      <ErrorText>{error}</ErrorText>
      {loading && <Loading />}
      {report && (
        <>
          <section className="panel">
            <h2>Receipt {reference(report.id)}</h2>
            <Status value={report.status} />
            <dl className="mt-4 grid gap-4 sm:grid-cols-2">
              <Fact label="Category">{CATEGORIES[report.category] ?? report.category}</Fact>
              <Fact label="Area">{report.areaName}</Fact>
              <Fact label="Location">{report.lat}, {report.lng}</Fact>
              <Fact label="Crew">{report.crewName ?? "Not assigned yet"}</Fact>
              <Fact label="Sent">{when(report.createdAt)}</Fact>
              {report.verifiedAt && <Fact label="Verified">{when(report.verifiedAt)}</Fact>}
              {report.note && <Fact label="Note">{report.note}</Fact>}
            </dl>
          </section>
          <section className="panel"><h2>Photos</h2><Photos api={api} report={report} /></section>
          <div className="panel"><Timeline events={report.events} /></div>
        </>
      )}
    </div>
  );
}
