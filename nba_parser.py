# Json Parser for NBA statistics/Results helper functions.

# --- Json Parser (Explicitly) ---

# Class created for specific exceptions thrown in parser when json cannot be parsed.
class JSONParseError(Exception):
    pass

# Skips over whitespace characters in the string s starting from index i and returns the next non-whitespace index.
def _skip_ws(s, i):
    n = len(s)
    while i < n and s[i] in ' \t\r\n':
        i += 1
    return i


"""
Parses a JSON string value starting at index i and returns
(parsed_string, new_index)
"""
def _parse_string(s, i):
    if i >= len(s) or s[i] != '"':
        raise JSONParseError(f'Expected " at pos {i}')
    i += 1
    out = []
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == '"':
            return ''.join(out), i + 1
        if ch == '\\':
            i += 1
            if i >= n:
                raise JSONParseError("Unfinished escape")
            esc = s[i]
            if esc == '"': out.append('"')
            elif esc == '\\': out.append('\\')
            elif esc == '/': out.append('/')
            elif esc == 'b': out.append('\b')
            elif esc == 'f': out.append('\f')
            elif esc == 'n': out.append('\n')
            elif esc == 'r': out.append('\r')
            elif esc == 't': out.append('\t')
            else:
                out.append(esc)
            i += 1
            continue
        out.append(ch)
        i += 1
    raise JSONParseError("Unterminated string")

"""
Parses a JSON number starting at index i and returns (number_value, new_index)
"""
def _parse_number(s, i):
    start = i
    n = len(s)

    #Handles negative vals.
    if i < n and s[i] == '-':
        i += 1

    if i < n and s[i] == '0':
        i += 1
    else:
        if i >= n or not s[i].isdigit():
            raise JSONParseError(f"Invalid number at {start}")
        while i < n and s[i].isdigit():
            i += 1

    if i < n and s[i] == '.':
        i += 1
        if i >= n or not s[i].isdigit():
            raise JSONParseError(f"Invalid fraction at {start}")
        while i < n and s[i].isdigit():
            i += 1

    num_str = s[start:i]
    if '.' in num_str:
        return float(num_str), i
    else:
        return int(num_str), i


# Parses a fixed literal:  "true", "false", or "null" at index i and returns (mapped_python_value, new_index).
def _parse_literal(s, i, literal, value):
    n = len(literal)
    if s[i : i + n] != literal:
        raise JSONParseError(f'Expected {literal} at {i}')
    return value, i + n

# Parses a JSON array starting at index i and returns (python_list, new_index).
def _parse_array(s, i):
    if s[i] != '[':
        raise JSONParseError(f'Expected [ at {i}')
    i += 1
    arr = []
    i = _skip_ws(s, i)
    if i < len(s) and s[i] == ']':
        return arr, i+1
    while True:
        i = _skip_ws(s, i)
        val, i = _parse_value(s, i)
        arr.append(val)
        i = _skip_ws(s, i)
        if i >= len(s):
            raise JSONParseError("Unterminated array")
        if s[i] == ',':
            i += 1
            continue
        if s[i] == ']':
            return arr, i + 1
        raise JSONParseError(f'Expected , or ] at {i}')

# Parses a JSON object starting at index i and returns (python_dict, new_index).
def _parse_object(s, i):
    if s[i] != '{':
        raise JSONParseError(f'Expected {{ at {i}')
    i += 1
    obj = {}
    i = _skip_ws(s, i)
    if i < len(s) and s[i] == '}':
        return obj, i + 1
    while True:
        i = _skip_ws(s, i)
        if i >= len(s) or s[i] != '"':
            raise JSONParseError(f'Expected string key at {i}')
        key, i = _parse_string(s, i)
        i = _skip_ws(s, i)
        if i >= len(s) or s[i] != ':':
            raise JSONParseError(f'Expected : after key at {i}')
        i += 1
        i = _skip_ws(s, i)
        val, i = _parse_value(s, i)
        obj[key] = val
        i = _skip_ws(s, i)
        if i >= len(s):
            raise JSONParseError("Unterminated object")
        if s[i] == ',':
            i += 1
            continue
        if s[i] == '}':
            return obj, i+1
        raise JSONParseError(f'Expected , or }} at {i}')

"""
Looks at the current character and dispatches to
string / number / object / array / literal parsing, returning (value, new_index).
"""
def _parse_value(s, i):
    i = _skip_ws(s, i)
    if i >= len(s):
        raise JSONParseError("Unexpected end")
    ch = s[i]
    if ch == '"':
        return _parse_string(s, i)
    if ch == '{':
        return _parse_object(s, i)
    if ch == '[':
        return _parse_array(s, i)
    if ch == 't':
        return _parse_literal(s, i, 'true', True)
    if ch == 'f':
        return _parse_literal(s, i, 'false', False)
    if ch == 'n':
        return _parse_literal(s, i, 'null', None)
    return _parse_number(s, i)

# Parses an entire JSON text string into a Python object and ensures there’s no irrelevant trailling.
def json_loads(text):
    val, i = _parse_value(text, 0)
    i = _skip_ws(text, i)
    if i != len(text):
        raise JSONParseError(f"Trailing content at {i}")
    return val

# Function for loading json file (calls json_loads).
def json_load_file(path, encoding = 'utf-8'):
    with open(path, 'r', encoding = encoding) as f:
        return json_loads(f.read())


# --- NBA Results Helper Functions --- 

# Class created for situations in which json structure does not match NBA results format.
class NBAJSONShapeError(Exception):
    pass

# Checks if a Python object looks like an NBA API response.
def _is_nba_api_resultsets(obj):
    return isinstance(obj, dict) and isinstance(obj.get("resultSets"), list)

# Converts a list of row arrays and a headers list into a list of dictionaries mapping header -> value.
def _rows_to_records(headers, rows):
    out = []
    hlen = len(headers)
    for idx, r in enumerate(rows):
        if not isinstance(r, list):
            raise NBAJSONShapeError(f"rowSet[{idx}] is not a list")
        if len(r) != hlen:
            r = (r + [None] * hlen)[:hlen]
        out.append({headers[i]: r[i] for i in range(hlen)})
    return out

"""
Takes a parsed NBA JSON object, validates the structure,
and returns a dict mapping each result set name to its list of row dicts.
"""
def load_nba_resultsets_from_json_value(obj):
    if not _is_nba_api_resultsets(obj):
        raise NBAJSONShapeError("The Top-level object does not contain 'resultSets' list.")
    tables = {}
    for i, rs in enumerate(obj["resultSets"]):
        if not isinstance(rs, dict):
            raise NBAJSONShapeError(f"resultSets[{i}] is not an object")
        name = rs.get("name") or f"resultset_{i}"
        headers = rs.get("headers")
        rows = rs.get("rowSet")
        if not isinstance(headers, list) or not isinstance(rows, list):
            raise NBAJSONShapeError(f"resultSets[{i}] missing 'headers' or 'rowSet'")
        tables[name] = _rows_to_records(headers, rows)
    return tables

"""
Loads a .json file, parses it, and: if it’s an NBA resultSets object,
returns either all tables or a single named table,
otherwise, returns the raw parsed JSON object.
"""
def load_file(path, encoding = 'utf-8', preferred_set = None):
    if not path.lower().endswith('.json'):
        raise ValueError("This project supports JSON files only.")
    obj = json_load_file(path, encoding = encoding)

    if _is_nba_api_resultsets(obj):
        tables = load_nba_resultsets_from_json_value(obj)
        if preferred_set:
            if preferred_set not in tables:
                avail = ', '.join(sorted(tables.keys()))
                raise NBAJSONShapeError(
                    f"Preferred result set '{preferred_set}' not found. Available: {avail}"
                )
            return tables[preferred_set]
        return tables
    else:
        return obj


# --- Season tagging and Chunking --- 

# Adds a "SEASON_TYPE" field to each row based on whether the filename contains "playoffs".
def tag_season_type(rows, path):
    pname = path.lower()
    if "playoffs" in pname:
        season_type = "Playoffs"
    else:
        season_type = "Regular Season"

    for r in rows:
        r["SEASON_TYPE"] = season_type
    return rows

# Loads the "PlayerGameLogs" result set from an NBA JSON file and tags each row with "SEASON_TYPE".
def load_player_gamelogs(path, encoding = 'utf-8'):
    rows = load_file(path, encoding = encoding, preferred_set = "PlayerGameLogs")
    return tag_season_type(rows, path)


"""
Iterates over multiple season files, loads each into rows,
and yields (generator) those rows in chunks of at most chunk_size 
"""
def iter_season_files_chunks(paths, encoding = 'utf-8', chunk_size = 1000):

    for p in paths:
        rows = load_player_gamelogs(p, encoding = encoding)
        n = len(rows) 
        print(f"[chunks] Loaded {n} rows from {p} "
              f"(SEASON_TYPE={rows[0].get('SEASON_TYPE') if rows else 'unknown'})")
        for start in range(0, n, chunk_size):
            yield rows[start:start + chunk_size]


"""
Uses chunked loading to gather all player gamelog rows across files,
while also building sorted lists of unique players, teams, and season labels. 
Utilized in app.py.
"""
def load_all_data(season_files, chunk_size = 1000, encoding = "utf-8", season_range_labels = None):
    rows_all = []
    players = set()
    teams = set()
    seasons = set()

    for chunk in iter_season_files_chunks(
        season_files, encoding=encoding, chunk_size=chunk_size
    ):
        rows_all.extend(chunk)
        for r in chunk:
            p = r.get("PLAYER_NAME")
            t = r.get("TEAM_ABBREVIATION")
            s = r.get("SEASON_YEAR")
            if p:
                players.add(p)
            if t:
                teams.add(t)
            if s:
                seasons.add(s)

 
    season_strings = sorted(seasons, reverse = True)
    seasons_list = [s for s in season_strings if "-" in str(s)]

    #Optional filter depending on seasons chosen.
    if season_range_labels is not None:
        wanted = set(season_range_labels)
        seasons_list = [s for s in seasons_list if s in wanted]

    if not seasons_list and season_range_labels is not None:
        seasons_list = list(reversed(season_range_labels))
    else:
        seasons_list = sorted(seasons_list, reverse=True)

    return (
        rows_all,
        sorted(players),
        sorted(teams),
        seasons_list,
    )
