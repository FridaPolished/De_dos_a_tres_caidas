import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "wrestling.db"


@contextmanager
def _conn():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
        CREATE TABLE IF NOT EXISTS weight_classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            max_weight_kg REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS techniques (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS seasons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            event_date TEXT NOT NULL,
            season_id INTEGER NOT NULL,
            location TEXT,
            FOREIGN KEY (season_id) REFERENCES seasons(id)
        );
        CREATE TABLE IF NOT EXISTS wrestlers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            team_id INTEGER NOT NULL,
            weight_class_id INTEGER NOT NULL,
            FOREIGN KEY (team_id) REFERENCES teams(id),
            FOREIGN KEY (weight_class_id) REFERENCES weight_classes(id)
        );
        CREATE TABLE IF NOT EXISTS wrestler_profiles (
            wrestler_id INTEGER PRIMARY KEY,
            date_of_birth TEXT,
            hometown TEXT,
            nationality TEXT,
            gym TEXT,
            coach TEXT,
            years_active_since INTEGER,
            bio TEXT,
            photo_url TEXT,
            FOREIGN KEY (wrestler_id) REFERENCES wrestlers(id)
        );
        CREATE TABLE IF NOT EXISTS wrestling_lineages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            wrestler_id INTEGER NOT NULL,
            relationship TEXT NOT NULL,
            related_wrestler_id INTEGER,
            external_name TEXT,
            external_description TEXT,
            FOREIGN KEY (wrestler_id) REFERENCES wrestlers(id),
            FOREIGN KEY (related_wrestler_id) REFERENCES wrestlers(id)
        );
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER NOT NULL,
            weight_class_id INTEGER NOT NULL,
            wrestler_a_id INTEGER NOT NULL,
            wrestler_b_id INTEGER NOT NULL,
            FOREIGN KEY (event_id) REFERENCES events(id),
            FOREIGN KEY (weight_class_id) REFERENCES weight_classes(id),
            FOREIGN KEY (wrestler_a_id) REFERENCES wrestlers(id),
            FOREIGN KEY (wrestler_b_id) REFERENCES wrestlers(id)
        );
        CREATE TABLE IF NOT EXISTS match_results (
            match_id INTEGER PRIMARY KEY,
            winner_id INTEGER NOT NULL,
            method TEXT NOT NULL,
            winner_score INTEGER NOT NULL,
            loser_score INTEGER NOT NULL,
            FOREIGN KEY (match_id) REFERENCES matches(id),
            FOREIGN KEY (winner_id) REFERENCES wrestlers(id)
        );
        CREATE TABLE IF NOT EXISTS match_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_id INTEGER NOT NULL,
            technique_id INTEGER NOT NULL,
            wrestler_id INTEGER NOT NULL,
            points_awarded INTEGER NOT NULL,
            period INTEGER NOT NULL,
            FOREIGN KEY (match_id) REFERENCES matches(id),
            FOREIGN KEY (technique_id) REFERENCES techniques(id),
            FOREIGN KEY (wrestler_id) REFERENCES wrestlers(id)
        );
    """)
    con.close()


# ── Weight Classes ─────────────────────────────────────────────────────────

def get_weight_classes():
    with _conn() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM weight_classes ORDER BY max_weight_kg"
        ).fetchall()]

def insert_weight_class(name, max_weight_kg):
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO weight_classes (name, max_weight_kg) VALUES (?, ?)",
            (name, max_weight_kg),
        )


# ── Techniques ─────────────────────────────────────────────────────────────

def get_techniques():
    with _conn() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM techniques ORDER BY category, name"
        ).fetchall()]

def insert_technique(name, category):
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO techniques (name, category) VALUES (?, ?)",
            (name, category),
        )


# ── Teams ──────────────────────────────────────────────────────────────────

def get_teams():
    with _conn() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM teams ORDER BY name"
        ).fetchall()]

def insert_team(name):
    with _conn() as con:
        con.execute("INSERT OR IGNORE INTO teams (name) VALUES (?)", (name,))


# ── Seasons ────────────────────────────────────────────────────────────────

def get_seasons():
    with _conn() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM seasons ORDER BY start_date DESC"
        ).fetchall()]

def insert_season(name, start_date, end_date):
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO seasons (name, start_date, end_date) VALUES (?, ?, ?)",
            (name, start_date, end_date),
        )


# ── Events ─────────────────────────────────────────────────────────────────

def get_events():
    with _conn() as con:
        return [dict(r) for r in con.execute("""
            SELECT e.*, s.name as season_name
            FROM events e JOIN seasons s ON e.season_id = s.id
            ORDER BY e.event_date DESC
        """).fetchall()]

def insert_event(name, event_date, season_id, location=None):
    with _conn() as con:
        con.execute(
            "INSERT INTO events (name, event_date, season_id, location) VALUES (?, ?, ?, ?)",
            (name, event_date, season_id, location),
        )


# ── Wrestlers ──────────────────────────────────────────────────────────────

def get_wrestlers():
    with _conn() as con:
        return [dict(r) for r in con.execute("""
            SELECT w.*, t.name as team_name, wc.name as weight_class_name
            FROM wrestlers w
            JOIN teams t ON w.team_id = t.id
            JOIN weight_classes wc ON w.weight_class_id = wc.id
            ORDER BY w.name
        """).fetchall()]

def get_wrestler(wrestler_id):
    with _conn() as con:
        row = con.execute("""
            SELECT w.*, t.name as team_name, wc.name as weight_class_name
            FROM wrestlers w
            JOIN teams t ON w.team_id = t.id
            JOIN weight_classes wc ON w.weight_class_id = wc.id
            WHERE w.id = ?
        """, (wrestler_id,)).fetchone()
        return dict(row) if row else None

def insert_wrestler(name, team_id, weight_class_id):
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO wrestlers (name, team_id, weight_class_id) VALUES (?, ?, ?)",
            (name, team_id, weight_class_id),
        )
        return cur.lastrowid

def get_wrestler_stats(wrestler_id):
    with _conn() as con:
        total = con.execute("""
            SELECT COUNT(*) FROM matches
            WHERE wrestler_a_id = ? OR wrestler_b_id = ?
        """, (wrestler_id, wrestler_id)).fetchone()[0]

        wins = con.execute(
            "SELECT COUNT(*) FROM match_results WHERE winner_id = ?",
            (wrestler_id,),
        ).fetchone()[0]

        top_tech = con.execute("""
            SELECT t.name, COUNT(*) as uses
            FROM match_events me JOIN techniques t ON me.technique_id = t.id
            WHERE me.wrestler_id = ?
            GROUP BY t.id ORDER BY uses DESC LIMIT 1
        """, (wrestler_id,)).fetchone()

        return {
            "total_matches": total,
            "wins": wins,
            "losses": total - wins,
            "win_rate": wins / total if total > 0 else 0.0,
            "top_technique": top_tech["name"] if top_tech else "—",
        }


# ── Matches ────────────────────────────────────────────────────────────────

def get_matches():
    with _conn() as con:
        return [dict(r) for r in con.execute("""
            SELECT
                m.id, m.wrestler_a_id, m.wrestler_b_id,
                e.name as event_name, e.event_date,
                wc.name as weight_class_name,
                wa.name as wrestler_a_name, wb.name as wrestler_b_name,
                mr.winner_id, wr.name as winner_name,
                mr.method, mr.winner_score, mr.loser_score
            FROM matches m
            JOIN events e ON m.event_id = e.id
            JOIN weight_classes wc ON m.weight_class_id = wc.id
            JOIN wrestlers wa ON m.wrestler_a_id = wa.id
            JOIN wrestlers wb ON m.wrestler_b_id = wb.id
            LEFT JOIN match_results mr ON m.id = mr.match_id
            LEFT JOIN wrestlers wr ON mr.winner_id = wr.id
            ORDER BY e.event_date DESC
        """).fetchall()]

def insert_match(event_id, weight_class_id, wrestler_a_id, wrestler_b_id):
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO matches (event_id, weight_class_id, wrestler_a_id, wrestler_b_id) VALUES (?, ?, ?, ?)",
            (event_id, weight_class_id, wrestler_a_id, wrestler_b_id),
        )
        return cur.lastrowid

def insert_match_result(match_id, winner_id, method, winner_score, loser_score):
    with _conn() as con:
        con.execute(
            "INSERT OR REPLACE INTO match_results (match_id, winner_id, method, winner_score, loser_score) VALUES (?, ?, ?, ?, ?)",
            (match_id, winner_id, method, winner_score, loser_score),
        )

def get_match_events(match_id):
    with _conn() as con:
        return [dict(r) for r in con.execute("""
            SELECT me.*, t.name as technique_name, t.category, w.name as wrestler_name
            FROM match_events me
            JOIN techniques t ON me.technique_id = t.id
            JOIN wrestlers w ON me.wrestler_id = w.id
            WHERE me.match_id = ?
            ORDER BY me.period, me.id
        """, (match_id,)).fetchall()]

def insert_match_event(match_id, technique_id, wrestler_id, points_awarded, period):
    with _conn() as con:
        con.execute(
            "INSERT INTO match_events (match_id, technique_id, wrestler_id, points_awarded, period) VALUES (?, ?, ?, ?, ?)",
            (match_id, technique_id, wrestler_id, points_awarded, period),
        )


# ── Analytics ──────────────────────────────────────────────────────────────

def get_summary_stats():
    with _conn() as con:
        return {
            "wrestlers": con.execute("SELECT COUNT(*) FROM wrestlers").fetchone()[0],
            "events": con.execute("SELECT COUNT(*) FROM events").fetchone()[0],
            "matches": con.execute("SELECT COUNT(*) FROM matches").fetchone()[0],
            "completed_matches": con.execute("SELECT COUNT(*) FROM match_results").fetchone()[0],
        }

def get_win_method_breakdown():
    with _conn() as con:
        return [dict(r) for r in con.execute(
            "SELECT method, COUNT(*) as count FROM match_results GROUP BY method ORDER BY count DESC"
        ).fetchall()]

def get_top_techniques():
    with _conn() as con:
        return [dict(r) for r in con.execute("""
            SELECT t.name, t.category, COUNT(*) as uses, SUM(me.points_awarded) as total_points
            FROM match_events me JOIN techniques t ON me.technique_id = t.id
            GROUP BY t.id ORDER BY uses DESC LIMIT 10
        """).fetchall()]

def get_matches_per_event():
    with _conn() as con:
        return [dict(r) for r in con.execute("""
            SELECT e.name, e.event_date, COUNT(m.id) as match_count
            FROM events e LEFT JOIN matches m ON e.id = m.event_id
            GROUP BY e.id ORDER BY e.event_date
        """).fetchall()]

def get_wrestler_leaderboard():
    with _conn() as con:
        return [dict(r) for r in con.execute("""
            SELECT
                w.id, w.name, t.name as team_name, wc.name as weight_class_name,
                COUNT(DISTINCT m.id) as total_matches,
                COUNT(DISTINCT mr.match_id) as wins
            FROM wrestlers w
            JOIN teams t ON w.team_id = t.id
            JOIN weight_classes wc ON w.weight_class_id = wc.id
            LEFT JOIN matches m ON m.wrestler_a_id = w.id OR m.wrestler_b_id = w.id
            LEFT JOIN match_results mr ON mr.match_id = m.id AND mr.winner_id = w.id
            GROUP BY w.id
            ORDER BY wins DESC, total_matches DESC
        """).fetchall()]
