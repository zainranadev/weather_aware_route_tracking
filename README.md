# Weather-aware truck routing

React + Django app that helps a truck driver pick the safest route using weather
along the way, load weight, and travel time.

## Build phases

- [x] **Phase 0** – Monorepo scaffold, CI, env config
- [x] **Phase 1** – Geocoding + 3 route options, map with route selection
- [x] **Phase 2** – Checkpoints every 10/25/50 mi with ETAs
- [ ] **Phase 3** – Weather at each checkpoint's ETA (Open-Meteo)
- [ ] **Phase 4** – Risk engine + load rules
- [ ] **Phase 5** – Route summaries + recommendation
- [ ] **Phase 6** – Map UI: risk-coloured checkpoints, ETAs, cards
- [ ] **Phase 7** – Weather heatmap with 0–48 h slider
- [ ] **Phase 8** – Hardening, caching, performance
- [ ] **Phase 9** – Deploy, docs, walkthrough

## Run locally

Needs Python 3.12+, Node 20+, and a free [Mapbox token](https://account.mapbox.com).

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add MAPBOX_TOKEN
python manage.py runserver  # http://localhost:8000

# frontend (second terminal)
cd frontend
cp .env.example .env
npm install
npm run dev                 # http://localhost:5173 (proxies /api to Django)
```

Tests: `cd backend && python manage.py test`

## API

`POST /api/routes/`

```json
{ "origin": "Chicago, IL", "destination": "Denver, CO",
  "departure_time": "2026-12-10T14:00:00Z", "load_weight_lbs": 38000,
  "checkpoint_interval_miles": 25 }
```

`checkpoint_interval_miles` is optional (10, 25 or 50; default 25).

Returns the geocoded `origin` / `destination` and up to 3 `routes`
(`id`, `summary`, `distance_miles`, `duration_seconds`, GeoJSON `[lng, lat]` `geometry`,
and `checkpoints`: `{index, mile, lat, lng, eta}` at mile 0, every N miles, and the destination).
Errors return `{ "error": "..." }` (422 for unknown places / no route, 502 for provider failures).

## Decisions and assumptions

- **Mapbox** provides geocoding and directions (`alternatives=true`). It can return fewer
  than 3 routes for short or simple trips; the UI says so rather than hiding it.
  Phase 8 can add via-point alternatives to fill the gap.
- Geocoding is limited to the US by default (`GEOCODE_COUNTRY`).
- Load weight is capped at 80,000 lb (US gross vehicle limit).
- **ETAs** assume constant average speed: time is proportional to distance along the route,
  scaled to the provider's total distance and duration. Rest breaks and traffic changes
  are not modelled. The UI shows ETAs in the viewer's browser time zone for now.
- Checkpoint logic lives in `backend/routing/checkpoints.py` (pure functions, unit tested).
- Backend is stateless (no database) until a feature needs one.
