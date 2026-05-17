# Sport Metrics App — Technical Design Decisions

## Overview

A web application to track and visualize metrics from a local sport. Built to be simple to start, with a clear growth path toward a more robust, feature-rich app.

## Starting Stack

| Layer | Choice |
|---|---|
| Framework | Streamlit |
| Database | SQLite |
| Visualizations | Plotly (via `st.plotly_chart`) |
| Language | Python |

### Why Streamlit
- Pure Python — no HTML, CSS, or JavaScript required
- Fastest path from data to a working web UI
- Built-in support for charts and data tables
- Zero frontend tooling (no npm, no bundlers)

### Why SQLite
- Single file, zero setup or external services
- Good enough for local/small-scale data
- Easy to inspect and back up

### Why Plotly
- First-class Streamlit integration
- Interactive charts out of the box
- Familiar concepts if coming from D3

## Growth Path

When the app needs to scale beyond Streamlit's limitations (custom UI, multi-user auth, APIs):

| Layer | Upgrade To |
|---|---|
| Framework | FastAPI + Jinja2 or Next.js (React) |
| Database | PostgreSQL (via Prisma or SQLAlchemy) |
| Visualizations | Recharts / Tremor (React) or keep Plotly via API |
| Language | Python backend + TypeScript frontend (optional) |

### Triggers for migrating away from Streamlit
- Need for user authentication or role-based access
- Custom UI beyond what Streamlit widgets offer
- Multi-user concurrent usage at scale
- Need for a public-facing polished interface

## Domain Model

The app tracks **free wrestling** matches, athletes, and techniques using an object-oriented design. Entities are designed to be reusable and composable.

### Class Structure

```
Season
  └── Event (Meet)
        └── Match
              ├── Wrestler (x2, with WeightClass)
              ├── MatchResult (WinMethod, score)
              └── MatchEvent[] (Technique, points, period)
```

### Entities

| Class | Responsibility |
|---|---|
| `Wrestler` | Individual athlete — name, weight class, team. Owns stat methods. |
| `WrestlerProfile` | Biographical and fan-facing info — DOB, hometown, gym, bio text. Attached 1-to-1 to a Wrestler. |
| `WrestlingLineage` | A family/lineage relationship — links a wrestler to a relative (in-system or historical). |
| `Team` | Group of wrestlers. Aggregates team-level stats. |
| `WeightClass` | Lookup — weight category used to group matches. |
| `Season` | A competition season containing multiple events. |
| `Event` | A competition day (meet) containing multiple matches. |
| `Match` | A bout between two wrestlers — date, event, weight class. |
| `MatchResult` | Outcome of a match — winner, win method, score. |
| `WinMethod` | Enum — how the match ended (pin, technical fall, decision, disqualification, forfeit). |
| `Technique` | Reusable lookup — a wrestling move with a name and category (takedown, throw, etc.). |
| `MatchEvent` | A technique applied during a match — links Technique to a Match with points awarded and period. |

### Design Rationale

- **`Match` and `MatchResult` are separate** — a match can be recorded before its outcome is known.
- **`Technique` is a reusable lookup** — defined once, referenced across many `MatchEvent` records, making it easy to add new moves without changing structure.
- **Stats live on entities** — `Wrestler` exposes methods like `win_rate()`, `most_used_technique()`, `matches_by_season()`; `Team` aggregates across its wrestlers.
- **`MatchEvent` is the bridge** between a match and the techniques used in it, capturing points and period context.
- **`WrestlerProfile` is separate from `Wrestler`** — competitive data (matches, stats, team) and biographical data (fan info, history) have different update cadences and audiences. Keeping them separate avoids a bloated core entity.
- **`WrestlingLineage` handles two cases** — a relative can be another `Wrestler` in the system (linked by ID) or a historical/notable figure stored as a name + description. The `is_in_system` flag distinguishes them cleanly.

### Python Class Stubs

```python
from enum import Enum
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


class WinMethod(Enum):
    PIN = "pin"
    TECHNICAL_FALL = "technical_fall"
    DECISION = "decision"
    DISQUALIFICATION = "disqualification"
    FORFEIT = "forfeit"


class TechniqueCategory(Enum):
    TAKEDOWN = "takedown"
    THROW = "throw"
    REVERSAL = "reversal"
    EXPOSURE = "exposure"
    PENALTY = "penalty"


class LineageRelationship(Enum):
    FATHER = "father"
    MOTHER = "mother"
    SIBLING = "sibling"
    UNCLE = "uncle"
    AUNT = "aunt"
    COUSIN = "cousin"
    GRANDFATHER = "grandfather"
    OTHER = "other"


@dataclass
class WeightClass:
    id: int
    name: str              # e.g. "65kg"
    max_weight_kg: float


@dataclass
class Technique:
    id: int
    name: str              # e.g. "Single Leg", "Lateral Drop"
    category: TechniqueCategory


@dataclass
class WrestlingLineage:
    id: int
    relationship: LineageRelationship
    # Relative in the system — mutually exclusive with external fields
    related_wrestler: Optional["Wrestler"] = None
    # Relative not in the system (historical / notable figure)
    external_name: Optional[str] = None
    external_description: Optional[str] = None  # e.g. "Olympic champion 1984"

    @property
    def is_in_system(self) -> bool:
        return self.related_wrestler is not None


@dataclass
class WrestlerProfile:
    wrestler_id: int
    date_of_birth: Optional[date] = None
    hometown: Optional[str] = None
    nationality: Optional[str] = None
    gym: Optional[str] = None           # training gym / club
    coach: Optional[str] = None
    years_active_since: Optional[int] = None
    bio: Optional[str] = None           # fan-facing narrative text
    photo_url: Optional[str] = None


@dataclass
class Team:
    id: int
    name: str

    def wrestlers(self) -> list["Wrestler"]: ...
    def win_rate(self) -> float: ...


@dataclass
class Wrestler:
    id: int
    name: str
    team: Team
    weight_class: WeightClass
    profile: Optional[WrestlerProfile] = None
    lineage: list[WrestlingLineage] = field(default_factory=list)

    def matches(self) -> list["Match"]: ...
    def win_rate(self) -> float: ...
    def most_used_technique(self) -> Optional[Technique]: ...
    def matches_by_season(self, season: "Season") -> list["Match"]: ...
    def notable_relatives(self) -> list[WrestlingLineage]: ...


@dataclass
class Season:
    id: int
    name: str              # e.g. "2025-2026"
    start_date: date
    end_date: date

    def events(self) -> list["Event"]: ...
    def standings(self) -> list[dict]: ...


@dataclass
class Event:
    id: int
    name: str
    event_date: date
    season: Season
    location: Optional[str] = None

    def matches(self) -> list["Match"]: ...


@dataclass
class MatchResult:
    winner: Wrestler
    method: WinMethod
    winner_score: int
    loser_score: int


@dataclass
class MatchEvent:
    technique: Technique
    wrestler: Wrestler
    points_awarded: int
    period: int            # 1, 2, or overtime


@dataclass
class Match:
    id: int
    event: Event
    weight_class: WeightClass
    wrestler_a: Wrestler
    wrestler_b: Wrestler
    result: Optional[MatchResult] = None
    events: list[MatchEvent] = field(default_factory=list)
```

## Alternatives Considered

| Option | Reason Not Chosen |
|---|---|
| MERN (Mongo, Express, React, Node) | Familiar but heavy for an initial prototype; separate server + client setup |
| Next.js + Prisma + Recharts | Good growth path but more setup than needed to start |
| FastAPI + SQLite | More structured but adds frontend boilerplate too early |
| Raw D3.js | Powerful but high boilerplate; better suited for the mature app stage |

## Notes

- User has prior experience with MERN and D3
- D3 knowledge transfers well to Plotly and Recharts conceptually
- SQLite can be swapped to PostgreSQL with minimal code changes when needed
