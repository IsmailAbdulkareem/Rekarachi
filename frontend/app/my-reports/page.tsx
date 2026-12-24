"use client";

import Link from "next/link";
import AppShell from "../../components/AppShell";
import { Empty, ErrorText, Loading, Status } from "../../components/ui";
import { useApi, useLoad } from "../../lib/api";
import { when } from "../../lib/format";
import { CATEGORIES, type Report } from "../reports/shared";

export default function MyReports() {
  return <AppShell role="user" title="My reports"><Reports /></AppShell>;
}

function Reports() {
  const { data, error, loading, reload } = useLoad<Report[]>(useApi(), "/reports");
  return (
    <div className="grid gap-4">
      <div><button type="button" className="secondary" onClick={reload}>Refresh</button></div>
      <ErrorText>{error}</ErrorText>
      {loading && <Loading />}
      {data?.length === 0 && <Empty href="/report" action="Report garbage">You have not sent any reports yet.</Empty>}
      <ul className="grid gap-4 md:grid-cols-2">
        {data?.map((report) => (
          <li key={report.id}>
            <Link href={`/reports/${report.id}`} className="panel link-panel block">
              <Status value={report.status} />
              <h2 className="mt-2">{CATEGORIES[report.category] ?? report.category}, {report.areaName}</h2>
              <p className="muted">{when(report.createdAt)}</p>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
