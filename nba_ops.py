import datetime

# --- Primitive relational operators --- 

# Returns only the rows where predicate(row) is True.
def op_filter(rows, predicate):
    return [r for r in rows if predicate(r)]

# For each row, keeps only the specified columns and returns the new list of rows.
def op_project(rows, columns):
    out = []
    for r in rows:
        out.append({c: r.get(c) for c in columns})
    return out

# Groups rows into a dict where each key is key_func(row) and each value is the list of rows with that key.
def op_group_by(rows, key_func):
    groups = {}
    for r in rows:
        k = key_func(r)
        groups.setdefault(k, []).append(r)
    return groups

# Aggregates the values in column value_col across all rows, treating missing values as 0.
def op_aggregate(rows, value_col):
    return sum((r.get(value_col) or 0) for r in rows)

"""
Performs an inner join on a key computed from each side,
merge matches left/right rows into single dictionaries.
"""
def op_join(left_rows, right_rows, left_key_func, right_key_func):
    index = {}
    for r in right_rows:
        k = right_key_func(r)
        index.setdefault(k, []).append(r)

    out = []
    for l in left_rows:
        k = left_key_func(l)
        for r in index.get(k, []):
            joined = dict(r)
            joined.update(l)
            out.append(joined)
    return out


# --- Team Mapping Functionality ---

# Dictionary of team full names mapped to their abbreviations.
TEAM_NAME_TO_ABBR = {
    "hawks": "ATL",
    "celtics": "BOS",
    "nets": "BKN",
    "hornets": "CHA",
    "bulls": "CHI",
    "cavaliers": "CLE",
    "mavericks": "DAL",
    "nuggets": "DEN",
    "pistons": "DET",
    "warriors": "GSW",
    "rockets": "HOU",
    "pacers": "IND",
    "clippers": "LAC",
    "lakers": "LAL",
    "grizzlies": "MEM",
    "heat": "MIA",
    "bucks": "MIL",
    "timberwolves": "MIN",
    "pelicans": "NOP",
    "knicks": "NYK",
    "thunder": "OKC",
    "magic": "ORL",
    "76ers": "PHI",
    "suns": "PHX",
    "trailblazers": "POR",
    "kings": "SAC",
    "spurs": "SAS",
    "raptors": "TOR",
    "jazz": "UTA",
    "wizards": "WAS",
}

# Normalizes either a full team name or a 3-letter code into a standard 3-letter team abbreviation (Ensures consistency).
def team_to_abbr(name_or_abbr):
    key = name_or_abbr.strip().lower()
    if len(key) == 3:
        return key.upper()
    return TEAM_NAME_TO_ABBR.get(key)


# --- Season Differentiating Functions --- 

# Converts strings like "reg", "Regular Season", "playoffs", "both", "all" into one of "regular", "playoffs", or "both".
def _normalize_season_type_mode(s):
    if not s:
        return "both"
    s = s.strip().lower()
    if s.startswith("reg"):
        return "regular"
    if s.startswith("play"):
        return "playoffs"
    if s.startswith("both") or s == "all":
        return "both"
    return "both"

# Verifies whether a row’s SEASON_TYPE matches the requested mode ("regular", "playoffs", or "both").
def _season_type_matches(row, mode):
    if mode == "both":
        return True
    st = (row.get("SEASON_TYPE") or "").lower()
    if mode == "regular":
        return "regular" in st
    if mode == "playoffs":
        return "playoff" in st
    return True


# --- Query Specific Functions --- 

#Extracts just the YYYY-MM-DD part from a full game date string.
def _short_date(game_date_str):
    if not game_date_str:
        return ""
    return game_date_str[:10]

# Returns all game-log rows for a player on a specific date and season, with optional opponent and season-type filtering.
def player_stats_on_date(
    rows,
    player_name,
    season_year,
    date_str,
    opp_name_or_abbr = None,
    season_type_mode = "both",
):

    opp_abbr = None
    if opp_name_or_abbr:
        opp_abbr = team_to_abbr(opp_name_or_abbr)

    # Helper function for getting the correct matches for given player.
    def _matches(r):
        if not _season_type_matches(r, season_type_mode):
            return False
        if r.get("PLAYER_NAME") != player_name:
            return False
        if r.get("SEASON_YEAR") != season_year:
            return False
        gd = _short_date(r.get("GAME_DATE") or "")
        if gd != date_str:
            return False
        if opp_abbr:
            if opp_abbr not in (r.get("MATCHUP") or ""):
                return False
        return True

    games = op_filter(rows, _matches)
    return games

"""
Gets the count for how many games a team won against a specific opponent in a season,
and returns a list of per-game score details.
"""
def team_wins_vs_opponent(
    rows,
    team_name_or_abbr,
    season_year,
    opp_name_or_abbr,
    season_type_mode = "both",
):
    # Uses abbreviation function to ensure get abbreviations for chosen queried teams.
    team_abbr = team_to_abbr(team_name_or_abbr)
    opp_team_abbr = team_to_abbr(opp_name_or_abbr)

    # Selects the rows in which the selected team has won vs the opponent.
    winning_rows = op_filter(
        rows,
        lambda r: (
            _season_type_matches(r, season_type_mode)
            and r.get("TEAM_ABBREVIATION") == team_abbr
            and r.get("SEASON_YEAR") == season_year
            and opp_team_abbr in (r.get("MATCHUP") or "")
            and r.get("WL") == "W"
        ),
    )

    # Groups the winning rows by GAME_ID to get the all specific games.
    by_game = op_group_by(winning_rows, lambda r: r.get("GAME_ID"))
    win_game_ids = [gid for gid in by_game.keys() if gid is not None]

    if not win_game_ids:
        return 0, []


    left_rows = []
    right_rows = []

    # Builds left and right tables for joining functionallity 
    for gid in win_game_ids:
        # All of the rows for this game
        game_rows = op_filter(rows, lambda r: r.get("GAME_ID") == gid)

        if not game_rows:
            continue

        team_rows = op_filter(
            game_rows, lambda r: r.get("TEAM_ABBREVIATION") == team_abbr
        )
        opp_rows = op_filter(
            game_rows, lambda r: r.get("TEAM_ABBREVIATION") == opp_team_abbr
        )

        #Getting points for specific game.
        team_pts = op_aggregate(team_rows, "PTS")
        opp_pts = op_aggregate(opp_rows, "PTS")

        sample = team_rows[0] if team_rows else game_rows[0]

        # Left side team info (selected team).
        left_rows.append(
            {
                "GAME_ID": gid,
                "GAME_DATE": sample.get("GAME_DATE"),
                "MATCHUP": sample.get("MATCHUP"),
                "TEAM_ABBR": team_abbr,
                "TEAM_PTS": team_pts,
            }
        )

        # Right side team info (opponent selected team).
        right_rows.append(
            {
                "GAME_ID": gid,
                "OPP_ABBR": opp_team_abbr,
                "OPP_PTS": opp_pts,
            }
        )

    # Joining on game id.
    joined = op_join(
        left_rows,
        right_rows,
        left_key_func = lambda r: r["GAME_ID"],
        right_key_func = lambda r: r["GAME_ID"],
    )

    # Consolidating the game details.
    details = []
    for row in joined:
        details.append(
            {
                "GAME_ID": row["GAME_ID"],
                "GAME_DATE": row["GAME_DATE"],
                "MATCHUP": row["MATCHUP"],
                "TEAM_ABBR": row["TEAM_ABBR"],
                "OPP_ABBR": row["OPP_ABBR"],
                "TEAM_PTS": row["TEAM_PTS"],
                "OPP_PTS": row["OPP_PTS"],
                "SCORE": f"{row['TEAM_ABBR']} {row['TEAM_PTS']} - "
                         f"{row['OPP_ABBR']} {row['OPP_PTS']}",
            }
        )

    details.sort(key = lambda g: g["GAME_DATE"] or "")
    return len(details), details


# --- Application Specific Helper Functions ---

"""
From all of the rows and a given GAME_ID, find the opposing team and build a score string
Utilizes: filter, group by, and aggregation.
"""
def compute_opp_and_score(rows_all, game_id, team_abbr):

    game_rows = op_filter(rows_all, lambda r: r.get("GAME_ID") == game_id)
    if not game_rows:
        return None, None

    by_team = op_group_by(game_rows, lambda r: r.get("TEAM_ABBREVIATION"))
    team_rows = by_team.get(team_abbr, [])

    opp_abbr = None
    for abbr in by_team.keys():
        if abbr and abbr != team_abbr:
            opp_abbr = abbr
            break

    if not opp_abbr:
        return None, None

    opp_rows = by_team.get(opp_abbr, [])

    team_pts = op_aggregate(team_rows, "PTS")
    opp_pts = op_aggregate(opp_rows, "PTS")

    score = f"{team_abbr} {team_pts} - {opp_abbr} {opp_pts}"
    return opp_abbr, score

"""
Returns one representative row per GAME_ID for a player, given season list, optional opponent, season type,
and extra stat filters.
"""
def filter_player_games_core(
    rows,
    player_name,
    seasons_to_use,
    opp_abbr,
    season_type_mode,
    filters=None,
):

    if filters is None:
        filters = []

    def _predicate(r):
        if r.get("PLAYER_NAME") != player_name:
            return False
        if r.get("SEASON_YEAR") not in seasons_to_use:
            return False
        if not _season_type_matches(r, season_type_mode):
            return False
        if opp_abbr:
            if opp_abbr not in (r.get("MATCHUP") or ""):
                return False

        #Apply additional stat filters.
        for flt in filters:
            col_name = flt.get("col")
            fop = flt.get("op")
            fval = flt.get("value")
            if not col_name or fop is None or fval is None:
                continue
            game_val = r.get(col_name) or 0

            if fop == ">=" and not (game_val >= fval):
                return False
            if fop == ">" and not (game_val > fval):
                return False
            if fop == "<=" and not (game_val <= fval):
                return False
            if fop == "<" and not (game_val < fval):
                return False

        return True

    #Filter rows for specified player, season/seasons, opponent, season type, and stat filters.
    filtered = op_filter(rows, _predicate)

    #Group by GAME_ID to avoid duplicates.
    by_game = op_group_by(filtered, lambda r: r.get("GAME_ID"))
    games = []
    for gid, rows_for_game in by_game.items():
        if gid is None or not rows_for_game:
            continue
        games.append(rows_for_game[0])

    return games

"""
Helper Function that filters games for a player,
computes aggregated stats (total or averages), and returns both summary rows
and detailed per-game rows for Application display.
"""
def player_query_aggregated(
    rows_all,
    player_name,
    seasons_to_use,
    opp_abbr,
    season_type_mode,
    stat_specs,
    filters,
    agg_choice,
):

    #Filter to one row per game for the player.
    games = filter_player_games_core(
        rows_all,
        player_name = player_name,
        seasons_to_use = seasons_to_use,
        opp_abbr = opp_abbr,
        season_type_mode = season_type_mode,
        filters = filters,
    )

    #Error Handling for empty fields.
    if not games:
        return [], []

    #Group by GAME_ID to get count of games.
    by_game = op_group_by(games, lambda r: r.get("GAME_ID"))
    n_games = len([gid for gid in by_game.keys() if gid is not None])

    #Get the summary data of rows (aggreagation based on avg or totals).
    summary_rows = []
    for spec in stat_specs:
        label = spec.get("label")
        col = spec.get("col")
        total = op_aggregate(games, col)

        #Checking if any game exists, if it exisits calculates avg or total.
        if n_games == 0:
            value = None
        else:
            if agg_choice.startswith("Average"):
                value = total / n_games
            else:
                value = total

        #Appending to the summary list.
        summary_rows.append(
            {
                "Stat": label,
                "Aggregation": agg_choice,
                "Value": None if value is None else round(value, 2),
                "Games": n_games,
            }
        )

    #Gets the detail data for rows (one per game, opposing team and scores).
    detail_rows = []
    for r in games:
        season_year = r.get("SEASON_YEAR")
        date_val = r.get("GAME_DATE")
        if isinstance(date_val, (datetime.datetime, datetime.date)):
            date_str_clean = date_val.strftime("%Y-%m-%d")
        elif isinstance(date_val, str) and "T" in date_val:
            date_str_clean = date_val.split("T")[0]
        else:
            date_str_clean = str(date_val)

        game_id = r.get("GAME_ID")
        team_abbr = r.get("TEAM_ABBREVIATION")

        opp_team, score = compute_opp_and_score(rows_all, game_id, team_abbr)

        row_out = {
            "Season": season_year,
            "Game Date": date_str_clean,
            "Player": r.get("PLAYER_NAME"),
            "Opposing Team": opp_team,
            "Score": score,
        }
        for spec in stat_specs:
            label = spec.get("label")
            col = spec.get("col")
            row_out[label] = r.get(col)
        detail_rows.append(row_out)

    # Restrict to only neccesary columns and uses projection only on selected statistics.
    proj_cols = ["Season", "Game Date", "Player", "Opposing Team", "Score"] + [
        spec["label"] for spec in stat_specs
    ]
    detail_rows = op_project(detail_rows, proj_cols)

    return summary_rows, detail_rows