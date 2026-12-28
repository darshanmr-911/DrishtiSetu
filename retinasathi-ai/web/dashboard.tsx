import { useEffect, useMemo, useRef, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { type Session, type Hospital, request, download } from "./api";
import { type Run } from "./clinical";
import { Button } from "./ui/button";
import "leaflet/dist/leaflet.css";

export function Locator({
  hospitals,
  run,
  s,
}: {
  hospitals: Hospital[];
  run: Run;
  s: Session;
}) {
  const map = useRef<HTMLDivElement>(null);
  const [enabled, enable] = useState(false);
  const [matches, setRows] =
    useState<{ hospital: Hospital; distance_km: number | null }[]>();
  const rows = useMemo(
    () =>
      matches ?? hospitals.map((hospital) => ({ hospital, distance_km: null })),
    [matches, hospitals],
  );
  useEffect(() => {
    if (!enabled || !rows.length) return;
    let remove = () => {},
      active = true;
    import("leaflet").then((L) => {
      if (!active || !map.current) return;
      const m = L.map(map.current);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution:
          '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).addTo(m);
      const points = rows.map(({ hospital: h }) => {
        const point = L.latLng(h.latitude, h.longitude);
        const tag = document.createElement("span");
        tag.textContent = h.name;
        L.circleMarker(point, { color: "#00665c" }).bindPopup(tag).addTo(m);
        return point;
      });
      m.fitBounds(L.latLngBounds(points), { maxZoom: 13, padding: [25, 25] });
      remove = () => m.remove();
    });
    return () => {
      active = false;
      remove();
    };
  }, [enabled, rows]);
  return (
    <>
      <form
        className="card stack"
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          run(async () => {
            const result = await request<{ matches: typeof rows }>(
              s,
              "hospitals/search?urgent=" + data.has("urgent"),
              "POST",
              [Number(data.get("lat")), Number(data.get("lon"))],
            );
            setRows(result.matches);
          });
        }}
      >
        <h2>Find ophthalmology services</h2>
        <div className="grid2">
          <label>
            Area latitude
            <input
              type="number"
              name="lat"
              step="any"
              min="-90"
              max="90"
              required
            />
          </label>
          <label>
            Area longitude
            <input
              type="number"
              name="lon"
              min="-180"
              max="180"
              step="any"
              required
            />
          </label>
        </div>
        <label className="row">
          <input type="checkbox" name="urgent" />
          Urgent eye services
        </label>
        <Button>Sort by distance</Button>
        <p>
          Use approximate area coordinates. Confirm hours and scheme eligibility
          directly with the hospital.
        </p>
      </form>
      {!rows.length ? (
        <div className="card">
          No verified hospitals available for this search.
        </div>
      ) : (
        <>
          <Button variant="outline" onClick={() => enable(!enabled)}>
            {enabled ? "Hide map" : "Load map from OpenStreetMap"}
          </Button>
          {enabled && (
            <div ref={map} className="relative z-0 h-80 rounded-xl" />
          )}
          {rows.map(({ hospital: h, distance_km: d }) => (
            <article key={h.id} className="card stack">
              <h2>
                {h.name} {d !== null && " · " + d + " km straight line"}
              </h2>
              <p>
                {h.hours} · {h.phone}
              </p>
              <p>Listed schemes · {h.schemes.join(", ") || "None recorded"}</p>
              <a href={h.source} rel="noreferrer" target="_blank">
                Verification source · {h.verified_on}
              </a>
            </article>
          ))}
        </>
      )}
    </>
  );
}

export function Operations({ s, run }: { s: Session; run: Run }) {
  const [stats, setStats] = useState<Record<string, number>>({});
  const [info, setInfo] = useState<{
    events: number;
    accounts: { username: string; role: string; active: boolean }[];
  }>();
  useEffect(() => {
    run(async () => {
      if (s.role === "admin") setInfo(await request(s, "admin"));
      else setStats(await request(s, "analytics"));
    });
  }, [s, run]);
  if (s.role === "admin")
    return (
      <div className="card stack">
        <h2>Facility accounts</h2>
        {info?.accounts.map((row) => (
          <div key={row.username} className="row justify-between">
            {row.username}
            <span className="tag">
              {row.role} · {row.active ? "Active" : "Disabled"}
            </span>
          </div>
        ))}
        <p>{info?.events} recorded audit events</p>
      </div>
    );
  const data = Object.entries(stats).map(([label, count]) => ({
    label,
    count,
  }));
  return (
    <div className="card stack">
      <h2>Screening activity · assigned facility</h2>
      <p>
        Distinct patients per group. Groups can overlap. Counts below 10 and
        small complements are suppressed. These are screening results, not
        population prevalence.
      </p>
      {data.length ? (
        <ResponsiveContainer
          height={Math.max(245, data.length * 50)}
          width="100%"
        >
          <BarChart data={data} layout="vertical">
            <XAxis type="number" allowDecimals={false} />
            <YAxis type="category" width={140} dataKey="label" />
            <Tooltip />
            <Bar dataKey="count" fill="#089784" radius={5} />
          </BarChart>
        </ResponsiveContainer>
      ) : (
        <p>No groups available for disclosure.</p>
      )}
      <div className="row">
        {["pdf", "xlsx"].map((type) => (
          <Button
            key={type}
            variant="outline"
            onClick={() =>
              run(() =>
                download(s, "analytics?export=" + type, "aggregate." + type),
              )
            }
          >
            Export {type.toUpperCase()}
          </Button>
        ))}
      </div>
    </div>
  );
}
