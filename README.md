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
