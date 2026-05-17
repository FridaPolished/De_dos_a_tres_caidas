import db


def seed():
    for name, kg in [
        ("57kg", 57), ("65kg", 65), ("74kg", 74),
        ("86kg", 86), ("97kg", 97), ("125kg", 125),
    ]:
        db.insert_weight_class(name, kg)

    for name, cat in [
        ("Single Leg Takedown", "takedown"),
        ("Double Leg Takedown", "takedown"),
        ("Ankle Pick", "takedown"),
        ("Lateral Drop", "throw"),
        ("Gut Wrench", "throw"),
        ("High Amplitude Throw", "throw"),
        ("Reversal", "reversal"),
        ("Stand Up", "reversal"),
        ("Leg Lace", "exposure"),
        ("Bridge", "exposure"),
        ("Penalty", "penalty"),
    ]:
        db.insert_technique(name, cat)

    for name in ["Club Tlatelolco", "Escuela Nacional", "Club Jalisco", "Academia Norte", "Club Azteca"]:
        db.insert_team(name)

    db.insert_season("2024-2025", "2024-09-01", "2025-06-30")
    db.insert_season("2025-2026", "2025-09-01", "2026-06-30")

    seasons = {s["name"]: s["id"] for s in db.get_seasons()}
    db.insert_event("Torneo Apertura",        "2024-10-12", seasons["2024-2025"], "CDMX")
    db.insert_event("Copa Invernal",          "2025-01-18", seasons["2024-2025"], "Guadalajara")
    db.insert_event("Gran Prix Primavera",    "2025-04-05", seasons["2024-2025"], "Monterrey")
    db.insert_event("Torneo Apertura 2025",   "2025-10-11", seasons["2025-2026"], "CDMX")

    teams = {t["name"]: t["id"] for t in db.get_teams()}
    wcs   = {w["name"]: w["id"] for w in db.get_weight_classes()}

    for name, team, wc in [
        ("Emilio Vargas",   "Club Tlatelolco",  "65kg"),
        ("Rodrigo Fuentes", "Escuela Nacional",  "65kg"),
        ("Carlos Medina",   "Club Jalisco",      "74kg"),
        ("Andrés Reyes",    "Club Tlatelolco",   "74kg"),
        ("Tomás Guerrero",  "Academia Norte",    "86kg"),
        ("Héctor Salinas",  "Club Azteca",       "86kg"),
        ("Luis Peña",       "Escuela Nacional",  "57kg"),
        ("Marco Olvera",    "Club Tlatelolco",   "57kg"),
        ("Javier Morales",  "Club Jalisco",      "97kg"),
        ("Pedro Romero",    "Academia Norte",    "97kg"),
    ]:
        db.insert_wrestler(name, teams[team], wcs[wc])

    events   = {e["name"]: e["id"] for e in db.get_events()}
    wrestlers = {w["name"]: w["id"] for w in db.get_wrestlers()}
    techs    = {t["name"]: t["id"] for t in db.get_techniques()}

    def me(mid, tech, wrestler, pts, period):
        db.insert_match_event(mid, techs[tech], wrestlers[wrestler], pts, period)

    # Torneo Apertura ────────────────────────────────────────────────────────
    ev = events["Torneo Apertura"]

    m1 = db.insert_match(ev, wcs["65kg"], wrestlers["Emilio Vargas"], wrestlers["Rodrigo Fuentes"])
    db.insert_match_result(m1, wrestlers["Emilio Vargas"], "decision", 8, 3)
    me(m1, "Single Leg Takedown", "Emilio Vargas",   2, 1)
    me(m1, "Ankle Pick",          "Emilio Vargas",   2, 1)
    me(m1, "Reversal",            "Rodrigo Fuentes", 1, 2)
    me(m1, "Double Leg Takedown", "Emilio Vargas",   2, 2)
    me(m1, "Leg Lace",            "Emilio Vargas",   2, 2)

    m2 = db.insert_match(ev, wcs["74kg"], wrestlers["Carlos Medina"], wrestlers["Andrés Reyes"])
    db.insert_match_result(m2, wrestlers["Carlos Medina"], "technical_fall", 10, 0)
    me(m2, "Lateral Drop", "Carlos Medina", 4, 1)
    me(m2, "Gut Wrench",   "Carlos Medina", 2, 1)
    me(m2, "Gut Wrench",   "Carlos Medina", 2, 2)
    me(m2, "Bridge",       "Carlos Medina", 2, 2)

    m3 = db.insert_match(ev, wcs["86kg"], wrestlers["Tomás Guerrero"], wrestlers["Héctor Salinas"])
    db.insert_match_result(m3, wrestlers["Tomás Guerrero"], "pin", 0, 0)
    me(m3, "High Amplitude Throw", "Tomás Guerrero", 4, 1)

    m4 = db.insert_match(ev, wcs["57kg"], wrestlers["Luis Peña"], wrestlers["Marco Olvera"])
    db.insert_match_result(m4, wrestlers["Marco Olvera"], "decision", 6, 4)
    me(m4, "Double Leg Takedown", "Marco Olvera", 2, 1)
    me(m4, "Single Leg Takedown", "Luis Peña",    2, 1)
    me(m4, "Ankle Pick",          "Marco Olvera", 2, 2)
    me(m4, "Stand Up",            "Luis Peña",    1, 2)
    me(m4, "Reversal",            "Marco Olvera", 1, 2)

    # Copa Invernal ──────────────────────────────────────────────────────────
    ev = events["Copa Invernal"]

    m5 = db.insert_match(ev, wcs["65kg"], wrestlers["Emilio Vargas"], wrestlers["Rodrigo Fuentes"])
    db.insert_match_result(m5, wrestlers["Rodrigo Fuentes"], "decision", 7, 5)
    me(m5, "Double Leg Takedown", "Rodrigo Fuentes", 2, 1)
    me(m5, "Ankle Pick",          "Emilio Vargas",   2, 1)
    me(m5, "Leg Lace",            "Rodrigo Fuentes", 2, 2)
    me(m5, "Gut Wrench",          "Rodrigo Fuentes", 2, 2)
    me(m5, "Single Leg Takedown", "Emilio Vargas",   2, 2)

    m6 = db.insert_match(ev, wcs["97kg"], wrestlers["Javier Morales"], wrestlers["Pedro Romero"])
    db.insert_match_result(m6, wrestlers["Javier Morales"], "technical_fall", 10, 2)
    me(m6, "High Amplitude Throw", "Javier Morales", 4, 1)
    me(m6, "Gut Wrench",           "Javier Morales", 2, 1)
    me(m6, "Single Leg Takedown",  "Pedro Romero",   2, 2)
    me(m6, "Lateral Drop",         "Javier Morales", 2, 2)

    # Gran Prix Primavera ────────────────────────────────────────────────────
    ev = events["Gran Prix Primavera"]

    m7 = db.insert_match(ev, wcs["86kg"], wrestlers["Tomás Guerrero"], wrestlers["Héctor Salinas"])
    db.insert_match_result(m7, wrestlers["Héctor Salinas"], "decision", 9, 7)
    me(m7, "Lateral Drop",         "Héctor Salinas",  4, 1)
    me(m7, "Double Leg Takedown",  "Tomás Guerrero",  2, 1)
    me(m7, "Gut Wrench",           "Tomás Guerrero",  2, 2)
    me(m7, "Ankle Pick",           "Héctor Salinas",  2, 2)
    me(m7, "Leg Lace",             "Héctor Salinas",  2, 2)

    m8 = db.insert_match(ev, wcs["74kg"], wrestlers["Carlos Medina"], wrestlers["Andrés Reyes"])
    db.insert_match_result(m8, wrestlers["Andrés Reyes"], "pin", 0, 0)
    me(m8, "High Amplitude Throw", "Andrés Reyes", 4, 1)

    m9 = db.insert_match(ev, wcs["57kg"], wrestlers["Luis Peña"], wrestlers["Marco Olvera"])
    db.insert_match_result(m9, wrestlers["Luis Peña"], "decision", 8, 6)
    me(m9, "Single Leg Takedown", "Luis Peña",    2, 1)
    me(m9, "Reversal",            "Luis Peña",    1, 1)
    me(m9, "Double Leg Takedown", "Marco Olvera", 2, 2)
    me(m9, "Ankle Pick",          "Luis Peña",    2, 2)
    me(m9, "Stand Up",            "Marco Olvera", 1, 2)


if __name__ == "__main__":
    db.init_db()
    seed()
    print("Seed data loaded.")
