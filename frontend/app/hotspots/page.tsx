"use client";

import Link from "next/link";
import { Brand } from "../../components/AppShell";
import { Empty, ErrorText, Loading } from "../../components/ui";
import { request, useLoad } from "../../lib/api";
import WasteMap from "../report/WasteMap";

type Hotspot = { name: string; lat: number; lng: number; count: number; hotspot: boolean };

const publicApi = async <T,>(path: string) => (await request(null, path)).json() as Promise<T>;
const open = (count: number) => `${count} open ${count === 1 ? "report" : "reports"}`;

export default function Hotspots() {
  const { data, error, loading, reload } = useLoad<Hotspot[]>(publicApi, "/hotspots");
  return (
    <div className="shell">
      <header><Brand /><Link className="secondary" href="/report">Report garbage</Link></header>
      <main>
        <h1 className="page-title">Waste hotspots</h1>
        <div className="grid gap-4">
          <p className="muted">Open reports by area. Circles mark area centers, not exact addresses. An area with 3 or more is a hotspot.</p>
          <div><button type="button" className="secondary" onClick={reload}>Refresh</button></div>
          <ErrorText>{error}</ErrorText>
          <WasteMap
            label="Map of open reports by area"
            circles={(data ?? []).map(({ name, lat, lng, count, hotspot }) => ({
              lat, lng, radius: 8 + Math.min(count, 12) * 2, color: hotspot ? "#a5310f" : "#07654d", label: `${name}: ${open(count)}`,
            }))}
          />
          {loading && <Loading />}
          {data?.length === 0 && <Empty>No areas to show yet.</Empty>}
          <ol className="grid gap-3">
            {data?.map((area, index) => (
              <li key={area.name} className="panel flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold">{index + 1}. {area.name}</span>
                <span className="flex items-center gap-3">
                  {area.hotspot && <span className="badge badge-pending">Hotspot</span>}
                  {open(area.count)}
                </span>
              </li>
            ))}
          </ol>
        </div>
      </main>
    </div>
  );
}
