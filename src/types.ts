export interface Place {
  name: string;
  lat: number;
  lng: number;
}

export interface Checkpoint {
  index: number;
  /** Miles from the origin along the route. */
  mile: number;
  lat: number;
  lng: number;
  /** ISO 8601 estimated arrival time. */
  eta: string;
}

export interface RouteOption {
  id: string;
  summary: string;
  distance_miles: number;
  duration_seconds: number;
  /** GeoJSON order: [lng, lat] */
  geometry: [number, number][];
  checkpoints: Checkpoint[];
}

export interface RoutesResponse {
  origin: Place;
  destination: Place;
  departure_time: string;
  load_weight_lbs: number;
  checkpoint_interval_miles: number;
  routes: RouteOption[];
}

export const CHECKPOINT_INTERVALS = [10, 25, 50] as const;

export interface TripRequest {
  origin: string;
  destination: string;
  departure_time: string;
  load_weight_lbs: number;
  checkpoint_interval_miles: number;
}
