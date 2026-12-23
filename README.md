# city-events-3

Shard 3 of 4 — city event scraper for **NY, NC, MO, FL, GA, CA, NJ, WA, NE** (~2,300 cities).

Part of the Mission Mischief city events pipeline. Feeds into `city-events` (aggregator).

## Pipeline

1. `sitemap_status.csv` — pre-built, committed. Do not delete.
2. `phase2_parse_sitemaps.py` — parses sitemaps, finds calendar URLs
3. `phase3_scrape_events.py` — scrapes calendar pages for events
4. `clean_events.py` — filters noise (meetings, cancellations, board terms)
5. Commits `city_events_clean.csv` → picked up by `city-events` aggregator

## Schedule

Runs every other Monday at 3AM UTC. Manual trigger available.
