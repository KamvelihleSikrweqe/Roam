# ROAM

**The world, within reach.** A mobile-first, guest-first travel companion focused on making travel feel affordable and easy to plan.

## Current MVP
- Responsive travel discovery landing page.
- Budget-led destination idea explorer (illustrative South African estimates).
- No account or API key required to try the prototype.
- Installable PWA manifest, app icon and offline app-shell caching.

## Important product honesty
The current destination costs are prototype estimates, not live supplier prices, quotes or availability. The UI labels them accordingly. Do not present them as bookable inventory. Live travel data must come from licensed supplier/provider integrations and be clearly timestamped.

## Run locally
Serve this directory over HTTP, e.g. `python -m http.server 8000`, then open `http://localhost:8000`.

## Deploy
This is a static site. It can be deployed to a static host with the repository root as the publish directory and no build command.

## Next milestones
1. User-tested trip brief and itinerary flow.
2. Validated cost model and transparent uncertainty ranges.
3. Provider adapters for transport, stays, activities, weather and FX.
4. Optional sync and collaborative group trips.
5. Monitoring, privacy review, accessibility and automated tests.


## Travel intelligence API

The FastAPI service in `api/main.py` provides:
- `GET /health` — runtime and model configuration status.
- `POST /api/assistant` — conversational trip planning.
- `POST /api/plan` — structured budget-led planning fallback.

The service works without a model key using a transparent rules-based travel planner. To enable generative responses, set `GROQ_API_KEY` as a secret environment variable on the API service. Never commit provider keys. Free-tier inference is rate-limited and is not an unlimited production guarantee. If the model is unavailable, the API falls back to the rules-based planner.

### Render API configuration
- Runtime: Python 3.12
- Build: `pip install -r api/requirements.txt`
- Start: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`
