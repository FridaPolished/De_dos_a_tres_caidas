# Sport Metrics — Data Ingestion Service Design

## Overview

A separate service responsible for automatically populating the sport metrics database with wrestler profiles, match results, and statistics. Decoupled from the main Streamlit app so failures or changes in ingestion do not affect the user-facing application.

## Architecture

```
[ Scraper Service ]  ──writes──▶  [ SQLite / Postgres ]  ◀──reads──  [ Streamlit App ]
[ Video Analyzer ]  ──writes──▶  (same DB)
```

The ingestion service and the app share the same database. The service writes; the app reads. No direct communication between them — the database is the interface.

## Phases

### Phase 1 — Manual Entry (current)
Data is entered manually through the Streamlit app. No ingestion service yet. Establishes the data model and validates what fields are actually needed.

### Phase 2 — Web Scraper
Scrape wrestling federation websites and news sources for match results and wrestler profiles.

**Suggested stack:**
| Component | Choice |
|---|---|
| HTTP client | `httpx` (async, modern) |
| HTML parsing | `BeautifulSoup4` |
| JS-heavy sites | `Playwright` (headless browser) |
| Scheduling | `APScheduler` or a simple cron job |
| Language | Python |

**What to scrape:**
- Match results (winner, loser, method, score, event, date)
- Wrestler profiles (name, nationality, weight class, club/gym)
- Event calendars and standings

**Considerations:**
- Scraping is fragile — site structure changes break parsers
- Respect `robots.txt` and rate limits
- Store raw scraped data before parsing, so re-processing is possible without re-fetching

### Phase 3 — Video Analysis
Analyze wrestling match videos to extract structured data: wrestler identification, technique recognition, scoring events.

**Suggested approach:**
| Component | Choice |
|---|---|
| Vision model | Vision-capable LLM (e.g. Claude) or fine-tuned CV model |
| Video processing | `OpenCV` or `ffmpeg` for frame extraction |
| Source | YouTube, federation video archives |
| Language | Python |

**What to extract:**
- Match participants (from overlays, annotations, or visual recognition)
- Techniques applied and approximate timestamps
- Score progression per period
- Win method

**Considerations:**
- High complexity — treat as a separate experiment before integrating
- Quality heavily depends on video quality and camera angles
- May require a labeled dataset to fine-tune technique recognition
- LLM-based vision (frame-by-frame analysis) is a lower-effort starting point than training a custom model

## Integration Contract

The ingestion service must conform to the domain model defined in `sport-metrics-design.md`. Specifically:

- Wrestler records must reference a valid `Team` and `WeightClass`
- Match records must reference a valid `Event` and two `Wrestler` records
- Techniques must be matched against the existing `Technique` lookup table (create if missing)
- Lineage data populates `WrestlingLineage` records — external figures go in the `external_name` / `external_description` fields

## Open Questions

- Which federation websites are the primary sources?
- Are match videos publicly available or behind a login?
- How should conflicts be handled when scraped data differs from manually entered data?
- Should scraped records be flagged as unverified until reviewed?
