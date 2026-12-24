"use client";

import type { Map } from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";

type Circle = { lat: number; lng: number; radius: number; color: string; label?: string };

export default function WasteMap({ circles, label, onPick }: { circles: Circle[]; label: string; onPick?: (lat: number, lng: number) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const latest = useRef({ circles, onPick });
  const redraw = useRef<(() => void) | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    latest.current = { circles, onPick };
    redraw.current?.();
  }, [circles, onPick]);

  useEffect(() => {
    let active = true;
    let map: Map | undefined;
    import("leaflet").then(
      (L) => {
        if (!active || !box.current) return;
        const view = (map = L.map(box.current).setView([24.87, 67.08], 11));
        L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
          maxZoom: 19,
          attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        })
          .on("tileerror", () => setFailed(true))
          .addTo(view);
        const layer = L.layerGroup().addTo(view);
        view.on("click", ({ latlng }) => {
          const point = latlng.wrap();
          latest.current.onPick?.(point.lat, point.lng);
        });
        redraw.current = () => {
          layer.clearLayers();
          for (const { lat, lng, radius, color, label: text } of latest.current.circles) {
            const circle = L.circleMarker([lat, lng], { radius, color, fillOpacity: 0.45 }).addTo(layer);
            if (text) circle.bindTooltip(text);
            if (latest.current.onPick && !view.getBounds().contains([lat, lng])) view.panTo([lat, lng]);
          }
        };
        redraw.current();
      },
      () => active && setFailed(true),
    );
    return () => {
      active = false;
      redraw.current = null;
      map?.remove();
    };
  }, []);

  return (
    <div className="grid gap-2">
      {failed && <p role="alert" className="notice">Some of the map could not load. You can continue without it.</p>}
      <div ref={box} className="map" role="region" aria-label={label} />
    </div>
  );
}
