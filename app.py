import streamlit as st
import plotly.express as px
import pandas as pd

import db
import seed_data

st.set_page_config(
    page_title="Lucha Libre Metrics",
    page_icon="🤼",
    layout="wide",
)

db.init_db()
if not db.get_wrestlers():
    seed_data.seed()

WIN_METHOD_LABELS = {
    "pin": "Pin",
    "technical_fall": "Technical Fall",
    "decision": "Decision",
    "disqualification": "Disqualification",
    "forfeit": "Forfeit",
}
WIN_METHODS = list(WIN_METHOD_LABELS.keys())

with st.sidebar:
    st.title("🤼 Lucha Libre")
    st.caption("Sport Metrics Tracker")
    st.divider()
    page = st.radio(
        "",
        ["🏠 Dashboard", "🤼 Wrestlers", "🎯 Matches", "📅 Events", "📊 Analytics", "➕ Data Entry"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Phase 1 — Manual Entry")


def fmt_method(m):
    return WIN_METHOD_LABELS.get(m, m) if m else "—"


def fmt_record(wins, total):
    losses = total - wins
    pct = f"{wins / total:.0%}" if total > 0 else "—"
    return f"{wins}W – {losses}L ({pct})"


# ── Dashboard ──────────────────────────────────────────────────────────────

def page_dashboard():
    st.title("Dashboard")

    stats = db.get_summary_stats()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Wrestlers", stats["wrestlers"])
    c2.metric("Events", stats["events"])
    c3.metric("Matches", stats["matches"])
    c4.metric("Completed", stats["completed_matches"])

    st.divider()

    left, right = st.columns([2, 1])

    with left:
        st.subheader("Recent Matches")
        matches = db.get_matches()
        if matches:
            rows = [
                {
                    "Event": m["event_name"],
                    "Date": m["event_date"],
                    "Weight": m["weight_class_name"],
                    "Bout": f"{m['wrestler_a_name']} vs {m['wrestler_b_name']}",
                    "Winner": m["winner_name"] or "TBD",
                    "Method": fmt_method(m["method"]),
                    "Score": f"{m['winner_score']}-{m['loser_score']}" if m["winner_name"] else "—",
                }
                for m in matches[:10]
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No matches recorded yet.")

    with right:
        st.subheader("Win Methods")
        methods = db.get_win_method_breakdown()
        if methods:
            df = pd.DataFrame(methods)
            df["label"] = df["method"].map(WIN_METHOD_LABELS)
            fig = px.pie(
                df, values="count", names="label",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            fig.update_layout(margin=dict(t=0, b=0, l=0, r=0), height=280)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No results yet.")

    st.divider()
    st.subheader("Wrestler Wins")
    lb = db.get_wrestler_leaderboard()
    if lb:
        df = pd.DataFrame(lb).head(8)
        fig = px.bar(
            df, x="name", y="wins",
            color="team_name",
            labels={"name": "", "wins": "Wins", "team_name": "Team"},
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        fig.update_layout(height=300, margin=dict(t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)


# ── Wrestlers ──────────────────────────────────────────────────────────────

def page_wrestlers():
    st.title("Wrestlers")

    lb = db.get_wrestler_leaderboard()
    if not lb:
        st.info("No wrestlers in the database.")
        return

    rows = [
        {
            "Name": w["name"],
            "Team": w["team_name"],
            "Weight Class": w["weight_class_name"],
            "W": w["wins"],
            "L": w["total_matches"] - w["wins"],
            "Win %": f"{w['wins'] / w['total_matches']:.0%}" if w["total_matches"] > 0 else "—",
        }
        for w in lb
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Wrestler Detail")

    name_to_id = {w["name"]: w["id"] for w in lb}
    selected = st.selectbox("Select a wrestler", list(name_to_id.keys()))

    if selected:
        wid = name_to_id[selected]
        wrestler = db.get_wrestler(wid)
        stats = db.get_wrestler_stats(wid)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Matches", stats["total_matches"])
        c2.metric("Wins", stats["wins"])
        c3.metric("Losses", stats["losses"])
        c4.metric("Win Rate", f"{stats['win_rate']:.0%}")

        st.markdown(
            f"**Team:** {wrestler['team_name']}  |  "
            f"**Weight Class:** {wrestler['weight_class_name']}  |  "
            f"**Signature Move:** {stats['top_technique']}"
        )

        all_matches = db.get_matches()
        wrestler_matches = [
            m for m in all_matches
            if m["wrestler_a_name"] == selected or m["wrestler_b_name"] == selected
        ]
        if wrestler_matches:
            st.markdown("**Match History**")
            rows = []
            for m in wrestler_matches:
                opponent = m["wrestler_b_name"] if m["wrestler_a_name"] == selected else m["wrestler_a_name"]
                result = "W" if m.get("winner_name") == selected else ("L" if m.get("winner_name") else "—")
                rows.append({
                    "Event": m["event_name"],
                    "Date": m["event_date"],
                    "Opponent": opponent,
                    "Result": result,
                    "Method": fmt_method(m["method"]),
                    "Score": f"{m['winner_score']}-{m['loser_score']}" if m.get("winner_name") else "—",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# ── Matches ────────────────────────────────────────────────────────────────

def page_matches():
    st.title("Matches")

    matches = db.get_matches()
    if not matches:
        st.info("No matches recorded yet.")
        return

    col1, col2 = st.columns(2)
    with col1:
        event_filter = st.selectbox(
            "Filter by Event",
            ["All Events"] + sorted({m["event_name"] for m in matches}),
        )
    with col2:
        wc_filter = st.selectbox(
            "Filter by Weight Class",
            ["All"] + [wc["name"] for wc in db.get_weight_classes()],
        )

    filtered = [
        m for m in matches
        if (event_filter == "All Events" or m["event_name"] == event_filter)
        and (wc_filter == "All" or m["weight_class_name"] == wc_filter)
    ]

    st.markdown(f"**{len(filtered)} match(es)**")

    for m in filtered:
        header = (
            f"**{m['wrestler_a_name']}** vs **{m['wrestler_b_name']}** "
            f"— {m['event_name']} ({m['event_date']}) | {m['weight_class_name']}"
        )
        with st.expander(header):
            if m.get("winner_name"):
                st.markdown(
                    f"**Winner:** {m['winner_name']} | "
                    f"**Method:** {fmt_method(m['method'])} | "
                    f"**Score:** {m['winner_score']}-{m['loser_score']}"
                )
            else:
                st.info("Result pending")

            events_data = db.get_match_events(m["id"])
            if events_data:
                st.markdown("**Techniques**")
                rows = [
                    {
                        "Period": e["period"],
                        "Wrestler": e["wrestler_name"],
                        "Technique": e["technique_name"],
                        "Category": e["category"].title(),
                        "Points": e["points_awarded"],
                    }
                    for e in events_data
                ]
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                st.caption("No technique events recorded.")


# ── Events ─────────────────────────────────────────────────────────────────

def page_events():
    st.title("Events")

    events = db.get_events()
    if not events:
        st.info("No events recorded.")
        return

    seasons = db.get_seasons()
    season_filter = st.selectbox(
        "Filter by Season",
        ["All Seasons"] + [s["name"] for s in seasons],
    )

    filtered = [
        e for e in events
        if season_filter == "All Seasons" or e["season_name"] == season_filter
    ]
    all_matches = db.get_matches()

    for event in filtered:
        event_matches = [m for m in all_matches if m["event_name"] == event["name"]]
        completed = sum(1 for m in event_matches if m.get("winner_name"))
        header = (
            f"**{event['name']}** — {event['event_date']} | "
            f"{event.get('location') or 'TBD'} | {len(event_matches)} match(es)"
        )
        with st.expander(header):
            st.markdown(
                f"**Season:** {event['season_name']} | "
                f"**Completed:** {completed}/{len(event_matches)}"
            )
            if event_matches:
                rows = [
                    {
                        "Weight": m["weight_class_name"],
                        "Bout": f"{m['wrestler_a_name']} vs {m['wrestler_b_name']}",
                        "Winner": m.get("winner_name") or "TBD",
                        "Method": fmt_method(m["method"]),
                        "Score": f"{m['winner_score']}-{m['loser_score']}" if m.get("winner_name") else "—",
                    }
                    for m in event_matches
                ]
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                st.caption("No matches in this event yet.")


# ── Analytics ──────────────────────────────────────────────────────────────

def page_analytics():
    st.title("Analytics")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Win Methods")
        methods = db.get_win_method_breakdown()
        if methods:
            df = pd.DataFrame(methods)
            df["label"] = df["method"].map(WIN_METHOD_LABELS)
            fig = px.pie(
                df, values="count", names="label",
                hole=0.45,
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No results recorded yet.")

    with col2:
        st.subheader("Top Techniques")
        techs = db.get_top_techniques()
        if techs:
            df = pd.DataFrame(techs)
            fig = px.bar(
                df, x="uses", y="name", orientation="h",
                color="category",
                labels={"uses": "Times Used", "name": "", "category": "Category"},
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            fig.update_layout(height=350, yaxis=dict(categoryorder="total ascending"))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No technique data yet.")

    st.divider()
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Matches per Event")
        event_counts = db.get_matches_per_event()
        if event_counts:
            df = pd.DataFrame(event_counts)
            fig = px.bar(
                df, x="name", y="match_count",
                labels={"name": "Event", "match_count": "Matches"},
                color_discrete_sequence=["#3498db"],
            )
            fig.update_layout(height=300, xaxis_tickangle=-25)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No events.")

    with col4:
        st.subheader("Wrestlers by Weight Class")
        lb = db.get_wrestler_leaderboard()
        if lb:
            df = pd.DataFrame(lb)
            wc_counts = df.groupby("weight_class_name").size().reset_index(name="count")
            fig = px.bar(
                wc_counts, x="weight_class_name", y="count",
                labels={"weight_class_name": "Weight Class", "count": "Wrestlers"},
                color_discrete_sequence=["#2ecc71"],
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No wrestlers.")


# ── Data Entry ─────────────────────────────────────────────────────────────

def page_data_entry():
    st.title("Data Entry")

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Add Wrestler", "Add Match", "Record Technique",
        "Add Event", "Add Technique", "Add Team",
    ])

    with tab1:
        st.subheader("Add Wrestler")
        teams = db.get_teams()
        weight_classes = db.get_weight_classes()
        if not teams or not weight_classes:
            st.warning("Add at least one team and one weight class before adding wrestlers.")
        else:
            with st.form("add_wrestler"):
                name = st.text_input("Name")
                team = st.selectbox("Team", teams, format_func=lambda t: t["name"])
                wc = st.selectbox("Weight Class", weight_classes, format_func=lambda w: w["name"])
                if st.form_submit_button("Add Wrestler"):
                    if name.strip():
                        db.insert_wrestler(name.strip(), team["id"], wc["id"])
                        st.success(f"Added {name.strip()}")
                    else:
                        st.error("Name cannot be empty.")

    with tab2:
        st.subheader("Add Match")
        events = db.get_events()
        weight_classes = db.get_weight_classes()
        all_wrestlers = db.get_wrestlers()

        if not events or not all_wrestlers:
            st.warning("Add events and wrestlers first.")
        else:
            event = st.selectbox(
                "Event",
                events,
                format_func=lambda e: f"{e['name']} ({e['event_date']})",
                key="m_event",
            )
            wc = st.selectbox(
                "Weight Class", weight_classes,
                format_func=lambda w: w["name"],
                key="m_wc",
            )
            eligible = [w for w in all_wrestlers if w["weight_class_id"] == wc["id"]]
            if len(eligible) < 2:
                st.warning(f"Need at least 2 wrestlers in {wc['name']} to schedule a match.")
            else:
                wa = st.selectbox("Wrestler A", eligible, format_func=lambda w: w["name"], key="m_wa")
                wb = st.selectbox(
                    "Wrestler B",
                    [w for w in eligible if w["id"] != wa["id"]],
                    format_func=lambda w: w["name"],
                    key="m_wb",
                )
                has_result = st.checkbox("Record result now")

                winner_id = method = None
                winner_score = loser_score = 0

                if has_result:
                    winner = st.selectbox("Winner", [wa, wb], format_func=lambda w: w["name"])
                    method = st.selectbox(
                        "Win Method", WIN_METHODS,
                        format_func=lambda m: WIN_METHOD_LABELS[m],
                    )
                    winner_score = st.number_input("Winner Score", 0, 100, 0)
                    loser_score = st.number_input("Loser Score", 0, 100, 0)
                    winner_id = winner["id"]

                if st.button("Add Match"):
                    mid = db.insert_match(event["id"], wc["id"], wa["id"], wb["id"])
                    if has_result and winner_id:
                        db.insert_match_result(mid, winner_id, method, winner_score, loser_score)
                    st.success(f"Match #{mid} added.")

    with tab3:
        st.subheader("Record Technique in Match")
        matches = db.get_matches()
        techniques = db.get_techniques()
        all_wrestlers_map = {w["id"]: w for w in db.get_wrestlers()}

        if not matches or not techniques:
            st.warning("Add matches and techniques first.")
        else:
            match = st.selectbox(
                "Match",
                matches,
                format_func=lambda m: (
                    f"#{m['id']} — {m['wrestler_a_name']} vs {m['wrestler_b_name']} ({m['event_name']})"
                ),
            )
            if match:
                wrestlers_in_match = [
                    all_wrestlers_map[match["wrestler_a_id"]],
                    all_wrestlers_map[match["wrestler_b_id"]],
                ]
                technique = st.selectbox(
                    "Technique", techniques,
                    format_func=lambda t: f"{t['name']} ({t['category']})",
                )
                wrestler = st.selectbox(
                    "Wrestler", wrestlers_in_match,
                    format_func=lambda w: w["name"],
                )
                points = st.number_input("Points Awarded", 0, 10, 2)
                period = st.selectbox("Period", [1, 2, 3], help="3 = Overtime")

                if st.button("Record Technique"):
                    db.insert_match_event(
                        match["id"], technique["id"], wrestler["id"], points, period
                    )
                    st.success(
                        f"Recorded {technique['name']} by {wrestler['name']} — {points} pts (Period {period})"
                    )

    with tab4:
        st.subheader("Add Event")
        seasons = db.get_seasons()
        if not seasons:
            st.warning("Add a season first.")
        else:
            with st.form("add_event"):
                name = st.text_input("Event Name")
                event_date = st.date_input("Date")
                season = st.selectbox("Season", seasons, format_func=lambda s: s["name"])
                location = st.text_input("Location (optional)")
                if st.form_submit_button("Add Event"):
                    if name.strip():
                        db.insert_event(name.strip(), str(event_date), season["id"], location or None)
                        st.success(f"Event '{name.strip()}' added.")
                    else:
                        st.error("Name cannot be empty.")

    with tab5:
        st.subheader("Add Technique")
        with st.form("add_technique"):
            name = st.text_input("Technique Name")
            category = st.selectbox(
                "Category", ["takedown", "throw", "reversal", "exposure", "penalty"]
            )
            if st.form_submit_button("Add Technique"):
                if name.strip():
                    db.insert_technique(name.strip(), category)
                    st.success(f"Technique '{name.strip()}' added.")
                else:
                    st.error("Name cannot be empty.")

    with tab6:
        st.subheader("Add Team")
        with st.form("add_team"):
            name = st.text_input("Team Name")
            if st.form_submit_button("Add Team"):
                if name.strip():
                    db.insert_team(name.strip())
                    st.success(f"Team '{name.strip()}' added.")
                else:
                    st.error("Name cannot be empty.")


# ── Router ─────────────────────────────────────────────────────────────────

PAGES = {
    "🏠 Dashboard":   page_dashboard,
    "🤼 Wrestlers":   page_wrestlers,
    "🎯 Matches":     page_matches,
    "📅 Events":      page_events,
    "📊 Analytics":   page_analytics,
    "➕ Data Entry":  page_data_entry,
}

PAGES[page]()
