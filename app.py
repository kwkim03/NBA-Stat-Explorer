import streamlit as st
import datetime
import nba_parser
import nba_ops

all_seasons_label = "All Seasons (2019-24)"
all_teams_label = "All Teams"
season_range = ["2019-20", "2020-21", "2021-22", "2022-23", "2023-24"]

# --- Interface Setup ---
st.set_page_config(
    page_title = "NBA Stats Explorer",
    layout = "wide"
)

st.title("NBA Stats Explorer")
st.write(
    """
    NBA query dashboard for running structured queries over NBA game logs based on specific team or player. 
    
    Data is parsed via `nba_parser`, and all query operations are executed using `nba_ops`.
    """
)

# Sidebar (info + chunk size modifier)
st.sidebar.header("NBA Stats Explorer Description")
st.sidebar.write(
    """
    - Utilizes a custom JSON parser & loader  
    - Ability to perform query-like operations for players or teams
    - Data is loaded **in chunks**:
    """
)

chunk_size = st.sidebar.number_input(
    "Chunk size for loading rows",
    min_value = 100,
    max_value = 5000,
    step = 100,
    value = 1000,
    help = "Modify how many rows per chunk are processed from each JSON file.",
)

st.sidebar.image("nba_logo.png", width=80)

# Season files, regular season and playoffs
files = [
    "players_2019-20.json",
    "players_2020-21.json",
    "players_2021-22.json",
    "players_2022-23.json",
    "players_2023-24.json",
    "players_playoffs_2019-20.json",
    "players_playoffs_2020-21.json",
    "players_playoffs_2021-22.json",
    "players_playoffs_2022-23.json",
    "players_playoffs_2023-24.json",
]

# Reads all JSON player game logs (regular + playoffs).
# Loads them in chunks (chunk_size) via iter_season_files_chunks inside nba_parser
@st.cache_data # caches the result so the data is not re-parsed when selecting player or team
def load_all_data_cached(chunk_size: int):
    return nba_parser.load_all_data(
        season_files = files,
        chunk_size = chunk_size,
        encoding = "utf-8",
        season_range_labels = season_range,
    )

rows_all, players_list, teams_list, seasons_list = load_all_data_cached(chunk_size)

if not rows_all:
    st.error(
        "No data was loaded. Check that your JSON files exist in the same folder "
        "as this app or update files."
    )

# Dropdown selectors
player_options = ["Select a player..."] + players_list
team_options = ["Select a team...", all_teams_label] + teams_list
season_options = ["Select a season...", all_seasons_label] + seasons_list
season_type_options = ["Regular Season", "Playoffs", "Both"]


### --- Helper functions ---

# Utilizes normalizing regular season, playoff, both names for mapping on dropdown selector
def season_type_label_to_mode(label: str) -> str:
    return nba_ops._normalize_season_type_mode(label)

# Maps labels on webpage to actual JSON column names on Player projection selectors
# PTS, REB, AST, STL, BLK, TOV, MIN map directly
def stat_to_column(stat_label: str) -> str:
    if stat_label == "3PTM":
        return "FG3M"
    if stat_label == "+/-":
        return "PLUS_MINUS"
    if stat_label == "W/L":
        return "WL"
    return stat_label

# Cleans date field from data, utilizes '_short_date' from nba_ops to strip time stamp from date
def clean_game_dates(rows):
    out = []
    for row in rows:
        new_row = row.copy()
        new_row["GAME_DATE"] = nba_ops._short_date(new_row.get("GAME_DATE"))
        out.append(new_row)
    return out

# For "All Seasons", sum up wins vs the opponent team across every season and merge all win details into one sorted list
# Utilizes team_wins_vs_opponent from nba_ops to gather win counts and details from data
def compute_team_wins_all_seasons(rows, team_abbr, opp_abbr, season_type_mode, seasons_for_all):
    total_wins = 0
    all_details = []
    for s in seasons_for_all:
        wins, details = nba_ops.team_wins_vs_opponent(
            rows,
            team_name_or_abbr = team_abbr,
            season_year = s,
            opp_name_or_abbr = opp_abbr,
            season_type_mode = season_type_mode,
        )
        total_wins += wins
        all_details.extend(details)
    all_details.sort(key = lambda g: g.get("GAME_DATE") or "")
    return total_wins, all_details


# Query type toggle (between Team and Player)
st.subheader("Query Setup")
query_type = st.radio(
    "Select Team or Player Query Type:",
    ["Team", "Player"],
    horizontal = True,
)

st.markdown("---")

# --- Main page ---
container = st.container() # contains selectors and dropdowns based on query type selection

with container:
    if query_type == "Player":
        st.markdown("### Player Selection")

        col1, col2 = st.columns(2)
        with col1:
            player = st.selectbox("Player", player_options, index=0)
        with col2:
            vs_team = st.selectbox("VS Team", team_options, index=0)

        col3, col4 = st.columns(2)
        with col3:
            season = st.selectbox("Season", season_options, index=0)
        with col4:
            season_type_label = st.selectbox("Season Type", season_type_options, index=0)

        # Optional date filter
        use_date_filter = st.checkbox("Filter by specific game date (optional)")

        if use_date_filter: # added calendar feature to select date
            date_value = st.date_input(
                "Game date",
                value = datetime.date(2023, 1, 1),  # any default inside the range
                min_value = datetime.date(2019, 10, 1), # limit from Oct 1 2019 (starting month for the 2019-20 season)
                max_value = datetime.date(2024, 4, 14), # to Apr 14 2024 (end of playoffs for 2023-24 season)
                key = "player_game_date",
            )
        else:
            date_value = None

        st.markdown("### Projection Selection") # projection/grouping by/aggregation of user selected statistics

        player_stats_labels = ["PTS", "REB", "AST", "STL", "BLK", "3PTM", "TOV", "+/-", "MIN"] 
        stat_cols = st.columns(3)
        selected_labels = []

        for i, stat in enumerate(player_stats_labels): # visual display, 3 statistics per row
            with stat_cols[i % 3]:
                checked = st.checkbox(
                    stat,
                    key = f"player_stat_{stat}",
                    value = (stat == "PTS"),
                )
                if checked:
                    selected_labels.append(stat)

        # Aggregation selection
        agg_choice = st.radio(
            "Aggregation",
            ["Total", "Average (Per Game)"],
            horizontal = True,
            key = "player_agg",
        )

        # Optional statistic filter feature
        enable_filters = st.checkbox("Filter games by one or more stat conditions (optional)")

        filters = []
        if enable_filters:
            if not selected_labels:
                st.info("Select at least one stat above to enable filtering.")
            else:
                # initialize session state
                if "num_filters" not in st.session_state:
                    st.session_state.num_filters = 1

                # buttons to add/remove filters
                btn_cols = st.columns([1, 1, 4])
                with btn_cols[0]: # Add filter button
                    if st.button("+ Add filter"):
                        st.session_state.num_filters += 1
                with btn_cols[1]: # Remove filter button (must keep at least 1 filter row)
                    if st.button("- Remove filter") and st.session_state.num_filters > 1:
                        st.session_state.num_filters -= 1

                # render each filter row
                for i in range(st.session_state.num_filters):
                    row_cols = st.columns([2, 1, 1])
                    with row_cols[0]:
                        f_label = st.selectbox( # choosing which stat this filter applies to
                            "Stat",
                            selected_labels,
                            key = f"filter_stat_{i}",
                        )
                    with row_cols[1]:
                        f_op = st.selectbox( # selecting comparison operator
                            "Op",
                            [">=", ">", "<=", "<"],
                            key = f"filter_op_{i}",
                        )
                    with row_cols[2]:
                        f_val = st.number_input( # inputting threshold value to compare
                            "Value",
                            value = 0.0,
                            key = f"filter_val_{i}",
                        )
                    filters.append( # maintains filter to use through player_query_aggregated from nba_ops
                        {
                            "label": f_label,
                            "col": stat_to_column(f_label),
                            "op": f_op,
                            "value": f_val,
                        }
                    )

    else:
        st.markdown("### Team Selection")

        col1, col2 = st.columns(2)
        with col1:
            team = st.selectbox("Team", ["Select a team..."] + teams_list, index=0)
        with col2:
            vs_team = st.selectbox("VS Team", ["Select a team..."] + teams_list, index=0)

        col3, col4 = st.columns(2)
        with col3:
            season = st.selectbox("Season", season_options, index=0)
        with col4:
            season_type_label = st.selectbox("Season Type", season_type_options, index=0)

        st.markdown("### Projection Selection")
        # Display W/L as a fixed stat (checked and disabled)
        st.checkbox(
            "W/L", 
            value = True, 
            disabled = True,
            key = "team_wl_display"
        )

        # Internal selected labels used by query logic
        selected_labels = ["W/L"]

    st.markdown("---")

    
    # Gather results based on prior selections
    run = st.button("Get Results")

    if run:
        season_type_mode = season_type_label_to_mode(season_type_label)

        # Shared normalization for seasons_to_use and opp_abbr
        if season == all_seasons_label:
            seasons_to_use = seasons_list
        elif season in seasons_list:
            seasons_to_use = [season]
        else:
            seasons_to_use = seasons_list  # fallback

        if vs_team in ("Select a team...", all_teams_label):
            opp_abbr = None
        else:
            opp_abbr = vs_team

        # Player Query
        if query_type == "Player":
            # Date based query case:
            # If the user selects a specific date, we ignore aggregation and pull the box score(s) for that date
            if date_value is not None and use_date_filter:
                if player == "Select a player...": # player must be selected
                    st.error("Please select a player.")
                else:
                    # If a specific season was chosen, only use that season
                    # If All Seasons, search through all seasons
                    search_seasons = seasons_list
                    if season not in ("Select a season...", all_seasons_label):
                        search_seasons = [season]

                    opp_name_or_abbr = vs_team if opp_abbr else None

                    date_str = date_value.strftime("%Y-%m-%d") # Format chosen date
                    all_games = []
                    for s in search_seasons:
                        # Collect all matching games across seasons
                        games = nba_ops.player_stats_on_date(
                            rows_all,
                            player_name = player,
                            season_year = s,
                            date_str = date_str,
                            opp_name_or_abbr = opp_name_or_abbr,
                            season_type_mode = season_type_mode,
                        )
                        all_games.extend(games)

                    if not all_games:
                        st.warning("No games found for that player on the selected date.")
                    else:
                        st.success(f"Found {len(all_games)} game(s) for {player} on {date_str}.")
                        st.write("### Game Details")

                        display_rows = []
                        for r in all_games:
                            # Clean up date
                            date_str_clean = nba_ops._short_date(r.get("GAME_DATE"))

                            season_year = r.get("SEASON_YEAR")
                            game_id = r.get("GAME_ID")
                            team_abbr = r.get("TEAM_ABBREVIATION")

                            opp_team, score = nba_ops.compute_opp_and_score(
                                rows_all, game_id, team_abbr
                            )

                            row_out = {
                                "Season": season_year,
                                "Game Date": date_str_clean,
                                "Player": r.get("PLAYER_NAME"),
                                "Opposing Team": opp_team,
                                "Score": score,
                            }

                            for label in selected_labels:
                                col_name = stat_to_column(label)
                                row_out[label] = r.get(col_name)

                            display_rows.append(row_out)

                        st.dataframe(display_rows, hide_index=True)

            # Aggregated query (with no date filter)
            else:
                if player == "Select a player...":
                    st.error("Please select a player.")
                elif season == "Select a season...":
                    st.error("Please select a season (or All Seasons).")
                elif not selected_labels:
                    st.error("Please select at least one statistic.")
                else:
                    st.success("Gathering Results:")

                    active_filters = filters if enable_filters and selected_labels else []

                    # map based on data column labels
                    stat_specs = [
                        {"label": label, "col": stat_to_column(label)}
                        for label in selected_labels
                    ]

                    # gather aggregated and game by game results
                    summary_rows, detail_rows = nba_ops.player_query_aggregated(
                        rows_all = rows_all,
                        player_name = player,
                        seasons_to_use = seasons_to_use,
                        opp_abbr = opp_abbr,
                        season_type_mode = season_type_mode,
                        stat_specs = stat_specs,
                        filters = active_filters,
                        agg_choice = agg_choice,
                    )

                    if not summary_rows and not detail_rows:
                        st.warning("No games matched the selected filters.")
                    else:
                        st.write("### Results") # aggregated results
                        st.dataframe(summary_rows, hide_index=True)

                        st.write("### Game Details") # statistic for each game by player
                        st.dataframe(detail_rows, hide_index=True)

        # Team Query
        else:
            if team == "Select a team..." or vs_team == "Select a team...":
                st.error("Please select both Team and VS Team.")
            elif season == "Select a season...":
                st.error("Please select a season (or All Seasons).")
            else:
                st.success("Gathering Results:")
                team_abbr = team
                opp_abbr_team = vs_team  # VS Team is required on team side

                if season == all_seasons_label: # all seasons selected -> use compute_team_wins_all_seasons
                    wins, wl_details = compute_team_wins_all_seasons(
                        rows_all,
                        team_abbr = team_abbr,
                        opp_abbr = opp_abbr_team,
                        season_type_mode = season_type_mode,
                        seasons_for_all = seasons_list,
                    )
                else: # individual season selected -> use team_wins_vs_opponent
                    wins, wl_details = nba_ops.team_wins_vs_opponent(
                        rows_all,
                        team_name_or_abbr = team_abbr,
                        season_year = season,
                        opp_name_or_abbr = opp_abbr_team,
                        season_type_mode = season_type_mode,
                    )

                results_rows = [
                    {"Stat": "W/L (wins)", "Number of Wins": wins}
                ]
                st.write("### Results")
                st.dataframe(results_rows, hide_index = True)

                if wl_details: # box score details
                    st.write("#### Win Details")
                    st.dataframe(clean_game_dates(wl_details), hide_index = True)

    else:
        st.info("Set your options above and click **Get Results** when ready.")