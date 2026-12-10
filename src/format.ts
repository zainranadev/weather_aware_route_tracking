export const ROUTE_COLORS = ["#1f6feb", "#8a4fd6", "#0b8f9a"];

export const routeLabel = (index: number) => `Route ${String.fromCharCode(65 + index)}`;

export function formatDuration(seconds: number): string {
  const totalMinutes = Math.round(seconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  return hours > 0 ? `${hours} h ${minutes} min` : `${minutes} min`;
}

export const formatMiles = (miles: number) => `${Math.round(miles).toLocaleString("en-US")} mi`;

/** Shown in the viewer's local time zone for now. */
export const formatEta = (iso: string) =>
  new Date(iso).toLocaleString("en-US", { weekday: "short", hour: "numeric", minute: "2-digit" });
