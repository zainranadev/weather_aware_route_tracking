import { FormEvent, useState } from "react";
import { CHECKPOINT_INTERVALS, type TripRequest } from "../types";

interface Props {
  loading: boolean;
  onSubmit: (trip: TripRequest) => void;
}

const pad = (n: number) => String(n).padStart(2, "0");

/** Next full hour in local time, formatted for <input type="datetime-local">. */
function defaultDeparture(): string {
  const d = new Date();
  d.setMinutes(0, 0, 0);
  d.setHours(d.getHours() + 1);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:00`;
}

export default function RouteForm({ loading, onSubmit }: Props) {
  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [departure, setDeparture] = useState(defaultDeparture);
  const [load, setLoad] = useState("38000");
  const [interval, setInterval] = useState<number>(25);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    onSubmit({
      origin: origin.trim(),
      destination: destination.trim(),
      departure_time: new Date(departure).toISOString(),
      load_weight_lbs: Number(load),
      checkpoint_interval_miles: interval,
    });
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <label>
        Origin
        <input value={origin} onChange={(e) => setOrigin(e.target.value)} placeholder="Chicago, IL" required />
      </label>
      <label>
        Destination
        <input value={destination} onChange={(e) => setDestination(e.target.value)} placeholder="Denver, CO" required />
      </label>
      <div className="form-row">
        <label>
          Departure
          <input type="datetime-local" value={departure} onChange={(e) => setDeparture(e.target.value)} required />
        </label>
        <label>
          Load (lb)
          <input
            type="number"
            min={1}
            max={80000}
            step={500}
            value={load}
            onChange={(e) => setLoad(e.target.value)}
            required
          />
        </label>
      </div>
      <label>
        Weather checkpoints
        <select value={interval} onChange={(e) => setInterval(Number(e.target.value))}>
          {CHECKPOINT_INTERVALS.map((miles) => (
            <option key={miles} value={miles}>
              Every {miles} miles
            </option>
          ))}
        </select>
      </label>
      <button type="submit" disabled={loading}>
        {loading ? "Finding routes…" : "Compare routes"}
      </button>
    </form>
  );
}
