import { useEffect, useMemo } from "react";
import { CircleMarker, MapContainer, Polyline, TileLayer, Tooltip, useMap } from "react-leaflet";
import type { LatLngBoundsExpression, LatLngTuple } from "leaflet";
import { ROUTE_COLORS, formatEta, formatMiles, routeLabel } from "../format";
import type { RoutesResponse } from "../types";

interface Props {
  result: RoutesResponse | null;
  selectedId: string | null;
  onSelect: (id: string) => void;
}

function FitBounds({ bounds }: { bounds: LatLngBoundsExpression | null }) {
  const map = useMap();
  useEffect(() => {
    if (bounds) map.fitBounds(bounds, { padding: [48, 48] });
  }, [map, bounds]);
  return null;
}

export default function RouteMap({ result, selectedId, onSelect }: Props) {
  // GeoJSON is [lng, lat]; Leaflet wants [lat, lng]. Convert once per result.
  const paths = useMemo(
    () =>
      result?.routes.map((route) => ({
        id: route.id,
        positions: route.geometry.map(([lng, lat]) => [lat, lng] as LatLngTuple),
      })) ?? [],
    [result],
  );

  const bounds = useMemo<LatLngBoundsExpression | null>(() => {
    if (!paths.length) return null;
    let minLat = Infinity, minLng = Infinity, maxLat = -Infinity, maxLng = -Infinity;
    for (const { positions } of paths) {
      for (const [lat, lng] of positions) {
        if (lat < minLat) minLat = lat;
        if (lat > maxLat) maxLat = lat;
        if (lng < minLng) minLng = lng;
        if (lng > maxLng) maxLng = lng;
      }
    }
    return [[minLat, minLng], [maxLat, maxLng]];
  }, [paths]);

  return (
    <MapContainer className="map" center={[39.5, -98.35]} zoom={4} preferCanvas>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <FitBounds bounds={bounds} />
      {paths.map(({ id, positions }, index) => {
        const selected = id === selectedId;
        return (
          // The key changes with selection so the selected route is re-added on top.
          <Polyline
            key={`${id}-${selected}`}
            positions={positions}
            pathOptions={{
              color: ROUTE_COLORS[index % ROUTE_COLORS.length],
              weight: selected ? 7 : 5,
              opacity: selected ? 0.95 : 0.5,
            }}
            eventHandlers={{ click: () => onSelect(id) }}
          >
            <Tooltip sticky>{routeLabel(index)}</Tooltip>
          </Polyline>
        );
      })}
      {result?.routes.map((route, index) =>
        route.id === selectedId
          ? route.checkpoints.slice(1, -1).map((cp) => (
              <CircleMarker
                key={`${route.id}-${cp.index}`}
                center={[cp.lat, cp.lng]}
                radius={5}
                pathOptions={{
                  color: ROUTE_COLORS[index % ROUTE_COLORS.length],
                  fillColor: "#fff",
                  fillOpacity: 1,
                  weight: 2.5,
                }}
              >
                <Tooltip>
                  {formatMiles(cp.mile)} from start · {formatEta(cp.eta)}
                </Tooltip>
              </CircleMarker>
            ))
          : null,
      )}
      {result && (
        <>
          <CircleMarker center={[result.origin.lat, result.origin.lng]} radius={8} pathOptions={{ color: "#05313d", fillColor: "#fff", fillOpacity: 1, weight: 3 }}>
            <Tooltip>{result.origin.name}</Tooltip>
          </CircleMarker>
          <CircleMarker center={[result.destination.lat, result.destination.lng]} radius={8} pathOptions={{ color: "#fff", fillColor: "#05313d", fillOpacity: 1, weight: 3 }}>
            <Tooltip>{result.destination.name}</Tooltip>
          </CircleMarker>
        </>
      )}
    </MapContainer>
  );
}
