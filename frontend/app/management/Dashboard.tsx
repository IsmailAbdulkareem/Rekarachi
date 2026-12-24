"use client";

import { useState } from "react";
import { ErrorText, Loading, Status } from "../../components/ui";
import { managementApi, useLoad } from "../../lib/api";
import { type Area, STATUS, when } from "../../lib/format";
import { CATEGORIES, options, PRIORITIES, type Report } from "../reports/shared";
import Detail from "./Detail";

const { pending, assigned, in_progress, resolved } = STATUS;

export default function Dashboard() {
  const [filters, setFilters] = useState({ status: "", priority: "", area: "" });
  const [selected, setSelected] = useState<string | null>(null);
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value)).toString();
  const queue = useLoad<Report[]>(managementApi, `/reports${query && `?${query}`}`);
  const areas = useLoad<Area[]>(managementApi, "/areas");
  const filter = (name: keyof typeof filters, label: string, labels: Record<string, string>) => (
    <label className="field">{label}
      <select value={filters[name]} onChange={(event) => setFilters({ ...filters, [name]: event.target.value })}>
        <option value="">All</option>
        {options(labels)}
      </select>
    </label>
  );

  return (
    <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
      <section aria-label="Report queue" className={selected ? "hidden lg:block" : ""}>
        <div className="grid gap-4">
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-1">
            {filter("status", "Status", { pending, assigned, in_progress, resolved })}
            {filter("priority", "Priority", PRIORITIES)}
            {filter("area", "Area", Object.fromEntries((areas.data ?? []).map(({ id, name }) => [id, name])))}
          </div>
          <ErrorText>{areas.error}</ErrorText>
          <div><button type="button" className="secondary" onClick={() => { queue.reload(); areas.reload(); }}>Refresh</button></div>
          <ErrorText>{queue.error}</ErrorText>
          {queue.loading && <Loading />}
          {queue.data?.length === 0 && <p className="panel muted">No reports match these filters.</p>}
          <ul className="grid gap-3">
            {queue.data?.map((report) => (
              <li key={report.id}>
                <button type="button" className="panel link-panel w-full" aria-pressed={selected === report.id} onClick={() => setSelected(report.id)}>
                  <span className="grid w-full gap-1 text-left">
                    <span className="flex flex-wrap items-center gap-2"><Status value={report.status} /> {PRIORITIES[report.priority]} priority</span>
                    <strong>{CATEGORIES[report.category] ?? report.category}, {report.areaName}</strong>
                    <span className="muted text-sm">{when(report.createdAt)}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </section>
      <section aria-label="Selected report" className="min-w-0">
        {selected ? (
          <>
            <div className="mb-3 lg:hidden"><button type="button" className="secondary" onClick={() => setSelected(null)}>Back to queue</button></div>
            <Detail key={selected} id={selected} onChange={queue.reload} />
          </>
        ) : <p className="panel muted">Select a report to see its details.</p>}
      </section>
    </div>
  );
}
