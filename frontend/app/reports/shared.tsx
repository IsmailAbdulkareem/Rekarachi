import type { ReactNode } from "react";
import { Photo } from "../../components/ui";
import type { Api } from "../../lib/api";
import { STATUS, when } from "../../lib/format";

export type Report = {
  id: string; status: string; version: number; priority: string; suggestedPriority: string | null;
  category: string; note: string; areaId: string; areaName: string; lat: number; lng: number;
  beforeId: string; afterId: string | null; crewId: string | null; crewName: string | null;
  createdAt: string; verifiedAt: string | null;
};
export type ReportDetail = Report & {
  events: { action: string; fromStatus: string | null; toStatus: string; note: string; createdAt: string }[];
};

export const CATEGORIES: Record<string, string> = {
  household: "Household garbage",
  construction: "Construction debris",
  drain: "Blocked drain",
  other: "Other",
};
export const PRIORITIES: Record<string, string> = { high: "High", medium: "Medium", low: "Low" };

const ACTIONS: Record<string, string> = {
  priority: "Priority changed",
  assign: "Crew assigned",
  start: "Cleanup started",
  proof: "Proof uploaded",
  reject: "Proof rejected",
  verify: "Cleanup verified",
};

export const options = (labels: Record<string, string>) =>
  Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>);

export const reference = (id: string) => id.slice(0, 8).toUpperCase();

export function Fact({ label, children }: { label: string; children: ReactNode }) {
  return <div><dt className="muted text-sm">{label}</dt><dd className="font-semibold break-words">{children}</dd></div>;
}

export function Photos({ api, report }: { api: Api; report: Report }) {
  return (
    <div className={report.afterId ? "grid gap-4 sm:grid-cols-2" : "max-w-xl"}>
      <figure>
        <figcaption className="mb-2 font-semibold">Before</figcaption>
        <Photo api={api} id={report.beforeId} alt={`Reported garbage in ${report.areaName}`} />
      </figure>
      {report.afterId && (
        <figure>
          <figcaption className="mb-2 font-semibold">{report.status === "resolved" ? "After" : "Proof"}</figcaption>
          <Photo api={api} id={report.afterId} alt={`Cleanup proof for ${report.areaName}`} />
        </figure>
      )}
    </div>
  );
}

export function Timeline({ events }: { events: ReportDetail["events"] }) {
  return (
    <section>
      <h2>Timeline</h2>
      <ol className="grid gap-3">
        {events.map((event, index) => (
          <li key={index} className="border-l-4 border-emerald-700 pl-3">
            <p className="font-semibold">{ACTIONS[event.action] ?? (event.fromStatus ? STATUS[event.toStatus] : "Report submitted")}</p>
            {event.note && <p className="break-words">{event.note}</p>}
            <p className="muted text-sm">{when(event.createdAt)}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
