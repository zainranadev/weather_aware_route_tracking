import type { RoutesResponse, TripRequest } from "./types";

const BASE_URL = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {}

/** DRF returns {field: ["msg"]} for validation errors and {error: "msg"} for provider errors. */
function messageFrom(body: unknown): string {
  if (body && typeof body === "object") {
    const record = body as Record<string, unknown>;
    if (typeof record.error === "string") return record.error;
    const fields = Object.entries(record)
      .map(([field, msgs]) => `${field.replace(/_/g, " ")}: ${Array.isArray(msgs) ? msgs.join(" ") : msgs}`)
      .join(" ");
    if (fields) return fields;
  }
  return "Something went wrong. Try again.";
}

export async function fetchRoutes(trip: TripRequest, signal?: AbortSignal): Promise<RoutesResponse> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}/api/routes/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(trip),
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new ApiError("Can't reach the server. Check that the backend is running.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(messageFrom(body));
  return body as RoutesResponse;
}
