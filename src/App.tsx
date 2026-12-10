import { CSSProperties, useRef, useState } from "react";
import { ApiError, fetchRoutes } from "./api";
import RouteForm from "./components/RouteForm";
import RouteMap from "./components/RouteMap";
import { ROUTE_COLORS, formatDuration, formatEta, formatMiles, routeLabel } from "./format";
import type { RoutesResponse, TripRequest } from "./types";

export default function App() {
  const [result, setResult] = useState<RoutesResponse | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const controller = useRef<AbortController | null>(null);

  async function handleSubmit(trip: TripRequest) {
    controller.current?.abort(); // ignore a stale in-flight request
    const current = new AbortController();
    controller.current = current;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRoutes(trip, current.signal);
      setResult(data);
      setSelectedId(data.routes[0]?.id ?? null);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      if (controller.current === current) setLoading(false);
    }
  }

  return (
    <div className="app">
      <aside className="panel">
        <header className="panel-header">
          <h1>Weather-aware routing</h1>
          <p>Compare routes by weather risk, load and travel time.</p>
        </header>
        <div className="panel-body">
          <RouteForm loading={loading} onSubmit={handleSubmit} />
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {!result && !error && <p className="hint">Enter a trip to compare up to three routes.</p>}
          {result && (
            <section aria-label="Route options">
              <p className="hint">
                {result.routes.length === 3
                  ? "3 routes found."
                  : `The routing provider found ${result.routes.length} route${result.routes.length === 1 ? "" : "s"} for this trip.`}
              </p>
              <ul className="routes">
                {result.routes.map((route, index) => (
                  <li key={route.id}>
                    <button
                      type="button"
                      className="route-card"
                      aria-pressed={route.id === selectedId}
                      style={{ "--route-color": ROUTE_COLORS[index % ROUTE_COLORS.length] } as CSSProperties}
                      onClick={() => setSelectedId(route.id)}
                    >
                      <span className="route-name">{routeLabel(index)}</span>
                      <span className="route-time">{formatDuration(route.duration_seconds)}</span>
                      <span className="route-meta">
                        {formatMiles(route.distance_miles)}
                        {route.summary && ` via ${route.summary}`}
                      </span>
                      <span className="route-meta">
                        Arrives {formatEta(route.checkpoints[route.checkpoints.length - 1].eta)} ·{" "}
                        {route.checkpoints.length} checkpoints
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </aside>
      <main className="map-wrap">
        <RouteMap result={result} selectedId={selectedId} onSelect={setSelectedId} />
      </main>
    </div>
  );
}
