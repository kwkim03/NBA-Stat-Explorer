NBA Stats Explorer

- Description: The project implements a NoSQL-style query engine designed to explore NBA player and team log data stored in JSON format. The data is gathered from the NBA API and covers a season range from the 2019-2020 to 2023-2024 seasons. The system loads in multiple regular and playoff season files and supports analytical queries from both player and team observational views. These queries can include but are not limited to calculating player totals and averages across different statistics, determining team wins against a specific opponent in a given season, and joining data across season types.

- Installation: User should follow the following steps to run the application:
    - Make sure the user has Python installed with version 3.9 or higher (version 3.11+ is preferred).
    - Ensure that the following files are in the same directory:
        - app.py
        - nba_ops.py
        - nba_parser.py
        - nba_logo.png
        - players_2019-20.json
        - players_2020-21.json
        - players_2021-22.json
        - players_2022-23.json
        - players_2023-24.json
        - players_playoffs_2019-20.json
        - players_playoffs_2020-21.json
        - players_playoffs_2021-22.json
        - players_playoffs_2022-23.json
        - players_playoffs_2013-24.json

-Navigate to the terminal under the directory containing the files and run the following:

    py -m pip install streamlit OR pip install streamlit
    py -m streamlit run app.py OR streamlit run app.py

-If the page is not opened automatically, please use the local URL provided in the terminal.

- Usage: Users can navigate the page based on preference of utilizing a team or player view
    - Team View
        - Team Selection: Please select a Team, a VS Team (Opponent), Season, and Season Type.
        - Projection Selection: This selection will always be toggled on for W/L, as team wins are focused.
        - Press ‘Get Results’ in order to gather total wins results versus an opponent and game details for the game score of each win.
    - Player View
        - Player Selection: Please select a Player, a VS Team (Opponent), Season, and Season Type.
            - (Optional) Filter by specific game date: user can choose a specific day to get results from
                - This allows the user to not be required to fill in VS Team (Opponent), Season, and Season Type fields. Player is still required.
        - Projection Selection: User selects which statistics would like to be included in the query results
        - Aggregation: Select between Total and Average (per game), this controls the output for all stats selected 
            - (Optional) Filter game by one or more stat conditions
                -The user will be able to add a filter on a specified stat chosen in the projection selection. They can modify a greater than (or equal to), less than (or equal to) operator and a specified value for each filter. This controls which games will be included in the query’s results. 
                - Users can press Add Filter to add additional filters or Remove Filter to remove the last inputted filter.
        - Press ‘Get Results’ in order to project a player’s aggregated statistics versus an opposing team and game details for the player’s box score of each game based on user-inputted conditions.
- License: 
    - Open licenses obtained from NBA_api: https://github.com/swar/nba_api/blob/master/LICENSE
- Author and Contact: 
    - Nolen Johnson, nolenjoh@usc.edu 
    - Kyle Kim, kwkim@usc.edu