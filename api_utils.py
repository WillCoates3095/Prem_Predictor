import requests
import glob
import pandas as pd
import os
from weather_service import get_weather_for_date, get_weather_forecast_for_date

API_KEY = '123'
BASE_URL = 'https://www.thesportsdb.com/api/v1/json'

def update_season_csv():
    csv_path = os.path.join(os.path.dirname(__file__), 'Seasons', '2026-2027.csv')
    try:
        response = requests.get('https://www.thesportsdb.com/season/4328-english-premier-league/2026-2027?csv=1&all=1', timeout=10)
        if response.status_code == 200:
            import re
            import html
            match = re.search(r"<textarea[^>]*>([^<]+)</textarea>", response.text)
            if match:
                csv_data = html.unescape(match.group(1))
                with open(csv_path, 'w') as f:
                    f.write(csv_data)
                print(f"CSV updated: {len(csv_data.splitlines())} rows")
                return True
    except Exception as e:
        print(f"CSV update failed: {e}")
    return False

def fetch_team_stats(): # uses API to get team id
    # Example fetch team stats from the API
    team_name = 'Leeds United'
    search_team_url = f'{BASE_URL}/{API_KEY}/searchteams.php'
    response = requests.get(search_team_url, params={'t': team_name})

    if response.status_code == 200:
        team_data = response.json()
        if team_data['teams']:
            leeds_team_id = team_data['teams'][0]['idTeam']
            print(f"Leeds United Team ID: {leeds_team_id}")
            print(f"Leeds United Data: {team_data}")
            return leeds_team_id
        else:
            print("No team found.")
            return None
    else:
        print(f"Error: {response.status_code}")
        return None

def fetch_next_game_details(leeds_team_id): # uses API for venue name and date of next game
    #Get Leeds next game details
    if 'leeds_team_id' in locals():
        next_game_url = f'{BASE_URL}/{API_KEY}/eventsnext.php'
        response = requests.get(next_game_url, params={'id': leeds_team_id})

        if response.status_code == 200:
            next_game_data = response.json()
            if next_game_data['events']:
                opponent = next_game_data['events'][0]['strAwayTeam'] if next_game_data['events'][0]['idHomeTeam'] == leeds_team_id else next_game_data['events'][0]['strHomeTeam']
                next_game = next_game_data['events'][0]
                print(f"Leeds United Next Game: {next_game['strEvent']} on {next_game['dateEvent']} at {next_game['strVenue']}\n")
                return next_game, opponent
            else:
                print("No upcoming games found.")
                return None
        else:
            print(f"Error: {response.status_code}")
            return None

def fetch_next_game(leeds_team_id):
    #Get Leeds next game
    if 'leeds_team_id' in locals():
        next_game_url = f'{BASE_URL}/{API_KEY}/eventsnext.php'
        response = requests.get(next_game_url, params={'id': leeds_team_id})

        if response.status_code == 200:
            next_game_data = response.json()
            if next_game_data['events']:
                next_game = next_game_data['events'][0]
                opponent = next_game['strAwayTeam'] if next_game['idHomeTeam'] == leeds_team_id else next_game['strHomeTeam']
                venue = 'Leeds United' if next_game['idHomeTeam'] == leeds_team_id else opponent
                forecast_date = next_game.get('dateEvent')
                forecast_time = (next_game.get('strTime') or next_game.get('strTimeLocal') or '')[:5]
                try:
                    forecast = get_weather_forecast_for_date(
                        forecast_date,
                        forecast_time,
                        venue,
                    )
                    hourly = forecast.get('hourly', {})
                    forecast_timestamp = f'{forecast_date}T{forecast_time}'
                    forecast_index = hourly.get('time', []).index(forecast_timestamp)
                    print(
                        f"Forecast for {forecast_timestamp} at {venue}: "
                        f"{hourly['temperature_2m'][forecast_index]}°C, "
                        f"humidity {hourly['relativehumidity_2m'][forecast_index]}%, "
                        f"wind {hourly['windspeed_10m'][forecast_index]} km/h, "
                        f"weather code {hourly['weathercode'][forecast_index]}"
                    )
                except (KeyError, ValueError, TypeError, IndexError, requests.RequestException) as error:
                    print(f'Forecast unavailable for {forecast_date} {forecast_time}: {error}')
                fetch_last_game(leeds_team_id)
                print(f"Leeds United Next Game: {next_game['strEvent']} on {next_game['dateEvent']} at {next_game['strVenue']}\n")
                print("Fetching previous games agaist:", opponent)
                return fetch_previous_games(opponent)
            else:
                print("No upcoming games found.")
                return []
        else:
            print(f"Error: {response.status_code}")
            return  []
def return_league_table(league_id=4328):
    league_table_url = f'{BASE_URL}/{API_KEY}/lookuptable.php'
    response = requests.get(league_table_url, params={'l': league_id})
    if response.status_code == 200:
        league_table_data = response.json()
        if league_table_data['table']:
            formatted_table = [
                f"{team['intRank']}. {team['strTeam']} - {team['intPoints']} points"
                for team in league_table_data['table'][:5]
            ]
            return formatted_table
        else:
            print("No league table data found.")
            return []

def fetch_last_game(leeds_team_id):
    #Get Leeds last game
    if 'leeds_team_id' in locals():
        season_file = 'Seasons/2026-2027.csv'
        try:
            season_df = pd.read_csv(season_file, usecols=['Home Team', 'Away Team', 'Home Score', 'Away Score'])
            leeds_games = season_df[
                (
                    season_df['Home Team'].isin(['Leeds', 'Leeds United'])
                    | season_df['Away Team'].isin(['Leeds', 'Leeds United'])
                )
                & season_df['Home Score'].notna()
                & season_df['Away Score'].notna()
                & season_df['Home Score'].astype(str).str.strip().ne('')
                & season_df['Away Score'].astype(str).str.strip().ne('')
            ]
            if not leeds_games.empty:
                game = leeds_games.iloc[-1]
                last_game = {
                    'strHomeTeam': game['Home Team'],
                    'strAwayTeam': game['Away Team'],
                    'intHomeScore': game['Home Score'],
                    'intAwayScore': game['Away Score'],
                    'goal_scorers': 'Unavailable from CSV'
                }
                print("Last played game found in the CSV file.")
                print(last_game)
                return last_game
        except Exception as e:
            print(f"Could not read {season_file}: {e}")

        last_game_url = f'{BASE_URL}/{API_KEY}/eventslast.php'
        response = requests.get(last_game_url, params={'id': leeds_team_id})

        if response.status_code == 200:
            last_game_data = response.json()
            if last_game_data['results']:
                last_game = last_game_data['results'][0]
                season_file = 'Seasons/2026-2027.csv'
                try:
                    season_df = pd.read_csv(season_file)
                except Exception as e:
                    print(f"Could not read {season_file}: {e}")
                    return None
                season_df['idEvent'] = season_df['idEvent'].astype(str).str.strip()
                if str(last_game['idEvent']) in season_df['idEvent'].values:
                    game_row = season_df['idEvent'] == str(last_game['idEvent']).strip()
                    if pd.isna(season_df.loc[game_row, 'Home Score'].values[0]) or pd.isna(season_df.loc[game_row, 'Away Score'].values[0]):
                        print("Last game scores are missing in the CSV file.")
                        season_df.loc[game_row, ['Home Score', 'Away Score']] = [float(last_game['intHomeScore']),float(last_game['intAwayScore'])]
                        print(f"Updated scores for game {last_game['idEvent']} in {season_file}.")
                        season_df.to_csv(season_file, index=False)
                    else:
                        print("Last game scores are already present in the CSV file.")
                else:
                    print(f"Game {last_game['idEvent']} not found in {season_file}. Skipping entry.")
                opponent = last_game['strAwayTeam'] if last_game['idHomeTeam'] == leeds_team_id else last_game['strHomeTeam']
                home_score = last_game['intHomeScore']
                away_score = last_game['intAwayScore']
                print(last_game)
                goal_scorers = fetch_goal_scorers(last_game['idEvent'])
                print(goal_scorers)
                return last_game
            else:
                print("No previous games found.")
        else:
            print(f"Error: {response.status_code}")
def fetch_goal_scorers(event_id):
    event_details_url = f"{BASE_URL}/{API_KEY}/lookupevent.php"
    response = requests.get(event_details_url, params={'id':event_id})
    if response.status_code != 200:
        print("error fetching goal scorers")
        return {"home": [], "away": []}
    event_data = response.json()
    if not event_data.get('events'):
        print("No goal scorer details")
        return {"home": [], "away": []}
    event = event_data['events'][0]
    print("Event details:", event)
    home_goal_scorers = event.get('strHomeGoalDetails')
    away_goal_scorers = event.get('strAwayGoalDetails')
    return {
        "home": home_goal_scorers.split('\n') if home_goal_scorers else [],
        "away": away_goal_scorers.split('\n') if away_goal_scorers else []
    }

def fetch_team_aliases(team_name):
    url = f"{BASE_URL}/{API_KEY}/searchteams.php"
    response = requests.get(url, params={"t": team_name})

    if response.status_code == 200:
        data = response.json()
        if data and "teams" in data and data["teams"]:
            team_info = data["teams"][0]
            aliases = [team_info["strTeam"]]
            if team_info.get("strAlternate"):
                aliases.extend(team_info["strAlternate"].split(", "))
            return aliases
        else:
            print(f"No team found.")
            return []
    else:
        print(f"Error fetching team aliases: {response.status_code}")

def fetch_previous_games(opponent):
    print(f"\nFetching aliases for {opponent}...")
    try:
        aliases = fetch_team_aliases(opponent)
        aliases.append(opponent.split()[0])
        print(f"Aliases found: {aliases}")
    except Exception as e:
        print(f"Error fetching aliases for {opponent}: {e}")
        aliases = [opponent.split()[0]]
        print(f"Using default alias: {aliases}")
    print(f"Searching CSV files for all Leeds vs {opponent} matches...")
    csv_files = glob.glob("Seasons/*.csv")

    all_matches = []
    for file in csv_files:
        print(f"Checking: {file}")
        try:
            season_df = pd.read_csv(file)
        except Exception as e:
            print(f"Could not read {file}: {e}")
            continue
        required_columns = [
            "strTimestamp",
            "Home Team",
            "Home Score",
            "Away Team",
            "Away Score"
        ]
        missing_columns = [
            column for column in required_columns
            if column not in season_df.columns
        ]
        if missing_columns:
            print(f"Skipping {file} - missing columns: {missing_columns}")
            continue
        home = season_df["Home Team"].astype(str)
        away = season_df["Away Team"].astype(str)
        # Search for matches using aliases
        matches = season_df[
            (
                home.str.contains("Leeds", case=False, na=False)
                &
                away.str.contains('|'.join(aliases), case=False, na=False)
            )
            |
            (
                home.str.contains('|'.join(aliases), case=False, na=False)
                &
                away.str.contains("Leeds", case=False, na=False)
            )
        ]
        if not matches.empty:
            print(f"Found {len(matches)} match(es) in {file}")
            all_matches.append(matches)

    if not all_matches:
        print(f"\nNo historical matches found between Leeds United and {opponent} in the CSV files.")
        return []
    all_matches_df = pd.concat(
        all_matches,
        ignore_index=True
    )
    # Convert timestamp to datetime
    all_matches_df["strTimestamp"] = pd.to_datetime(
        all_matches_df["strTimestamp"],
        errors="coerce"
    )
    all_matches_df = all_matches_df.sort_values(
        "strTimestamp",
        ascending=False
    )
    all_matches_df = all_matches_df.dropna()
    match_data_list = []
    print()
    for _, match in all_matches_df.iterrows():
        home_team = match['Home Team']
        away_team = match['Away Team']
        team_stat = match['Home Score'] if match['Home Team'] == 'Leeds United' or match["Home Team"] == "Leeds" else match['Away Score']
        opponent_stat = match['Away Score'] if match['Home Team'] == 'Leeds United' or match["Home Team"] == "Leeds" else match['Home Score']
        if opponent_stat == team_stat:
            result = 2
        elif team_stat > opponent_stat:
            result = 1 #Win
        else:
            result = 0
        venue_team = 'Leeds United' if 'Leeds' in str(home_team) else home_team
        match_date = match['strTimestamp'].strftime('%Y-%m-%d')
        match_time = match['strTimestamp'].strftime('%H:%M')
        weather = None
        try:
            weather = get_weather_for_date(match_date, match_time, venue_team)
            weather_index = weather['hourly']['time'].index(
                f'{match_date}T{match_time}'
            )
            weather_values = {
                'temperature_2m': weather['hourly']['temperature_2m'][weather_index],
                'relativehumidity_2m': weather['hourly']['relativehumidity_2m'][weather_index],
                'windspeed_10m': weather['hourly']['windspeed_10m'][weather_index],
                'weathercode': weather['hourly']['weathercode'][weather_index],
            }
            print(f'Weather at {venue_team}: {weather_values}')
        except (KeyError, ValueError, requests.RequestException) as error:
            print(f'Weather unavailable for {venue_team} on {match_date}: {error}')
        match_data_list.append({
            "team_stat": team_stat,
            "opponent_stat": opponent_stat,
            "result": result,
            "home_team": home_team,
            "date": match['strTimestamp'],
            "weather": weather,
        })
        print(
            f"{match['strTimestamp'].date()} | "
            f"{home_team} "
            f"{match['Home Score']} - "
            f"{match['Away Score']} "
            f"{away_team}"
        )
    print()
    return match_data_list
    #return all_matches_df
def fetch_season_points(): # using games from 2026-2027 season so far
    season_file='Seasons/2026-2027.csv'
    try:
        season_df = pd.read_csv(season_file)
    except Exception as e:
        print(f"Could not read {season_file}: {e}")
        return None
    required_columns = ["Home Team", "Home Score", "Away Team", "Away Score"]
    if not all(column in season_df.columns for column in required_columns):
        print(f"Missing required columns in {season_file}.")
        return None
    leeds_games = season_df[
        (season_df["Home Team"].str.contains("Leeds", case=False, na=False)) |
        (season_df["Away Team"].str.contains("Leeds", case=False, na=False))
    ]
    total_points = 0
    for _, game in leeds_games.iterrows():
        home_team = game["Home Team"]
        away_team = game["Away Team"]
        home_score = game["Home Score"]
        away_score = game["Away Score"]
        if pd.isna(home_score) or pd.isna(away_score):
            continue # skip missing values
        if home_team.lower() == "leeds united" or home_team.lower() == "leeds":
            if home_score > away_score:
                total_points += 3
            elif home_score == away_score:
                total_points += 1
        elif away_team.lower() == "leeds united" or away_team.lower() == "leeds":
            if away_score > home_score:
                total_points += 3
            elif away_score == home_score:
                total_points += 1
    return total_points
def last_five_games ():
    season_file = 'Seasons/2026-2027.csv'
    season_df = pd.read_csv(season_file)
    goals_conceded = 0
    goals_scored = 0
    try:
        leeds_games = season_df[
            (season_df["Home Team"].str.contains("Leeds", case=False, na=False)) |
            (season_df["Away Team"].str.contains("Leeds", case=False, na=False))
            ]
        Last_Games = []
        for _, game in leeds_games.iterrows():
            home_team = game["Home Team"]
            away_team = game["Away Team"]
            if_home = "H" if home_team.lower() == "leeds united" or home_team.lower() == "leeds" else "A"
            home_score = game["Home Score"]
            away_score = game["Away Score"]
            if pd.isna(home_score) or pd.isna(away_score):
                continue  # skip missing values

            match_timestamp = pd.to_datetime(game["strTimestamp"], errors="coerce")
            venue_team = "Leeds United" if if_home == "H" else home_team
            weather = None
            if pd.isna(match_timestamp):
                print(f"Weather unavailable for {venue_team}: invalid match timestamp.")
            else:
                match_date = match_timestamp.strftime("%Y-%m-%d")
                match_time = match_timestamp.strftime("%H:%M")
                try:
                    weather = get_weather_for_date(
                        match_date,
                        match_time,
                        venue_team,
                    )
                    weather_index = weather["hourly"]["time"].index(f"{match_date}T{match_time}")
                    weather_values = {
                        "temperature_2m": weather["hourly"]["temperature_2m"][weather_index],
                        "relativehumidity_2m": weather["hourly"]["relativehumidity_2m"][weather_index],
                        "windspeed_10m": weather["hourly"]["windspeed_10m"][weather_index],
                        "weathercode": weather["hourly"]["weathercode"][weather_index],
                    }
                    print(f"Weather at {venue_team}: {weather_values}")
                except (KeyError, ValueError, requests.RequestException) as error:
                    print(
                        f"Weather unavailable for {venue_team} on "
                        f"{match_date} {match_time}: {error}"
                    )
            
            if home_team.lower() == "leeds united" or home_team.lower() == "leeds":
                Last_Games.append({
                    "opponent": away_team,
                    "result": "Win" if home_score > away_score else "Draw" if home_score == away_score else "Loss",
                    "score": f"{int(home_score)}-{int(away_score)} ",
                    "home": if_home,
                    "date": match_timestamp,
                    "weather": weather,
                })
            elif away_team.lower() == "leeds united" or away_team.lower() == "leeds":
                Last_Games.append({
                    "opponent": home_team,
                    "result": "Win" if away_score > home_score else "Draw" if away_score == home_score else "Loss",
                    "score": f"{int(away_score)}-{int(home_score)} ",
                    "home": if_home,
                    "date": match_timestamp,
                    "weather": weather,
                })
        Last_Games = list(reversed(Last_Games[-5:]))  # Get the last 5 games
        print(f"TEST -- Last 5 Games: {Last_Games}")
        return Last_Games
    except Exception as e:
        print(f"Couldnt read the file: {e}")
        return []
def fetch_opponent_points(opponent):
    season_file = 'Seasons/2026-2027.csv'
    season_df = pd.read_csv(season_file)
    opponent_games = season_df[
        (season_df["Home Team"].str.contains(opponent, case=False, na=False)) |
        (season_df["Away Team"].str.contains(opponent, case=False, na=False))
    ]
    total_points = 0
    for _, game in opponent_games.iterrows():
        home_team = game["Home Team"]
        away_team = game["Away Team"]
        home_score = game["Home Score"]
        away_score = game["Away Score"]
        if pd.isna(home_score) or pd.isna(away_score):
            continue  # skip missing values
        if home_team.lower() == opponent.lower():
            if home_score > away_score:
                total_points += 3
            elif home_score == away_score:
                total_points += 1
        elif away_team.lower() == opponent.lower():
            if away_score > home_score:
                total_points += 3
            elif away_score == home_score:
                total_points += 1
    print(total_points)
    return total_points
# use weather api and use the dates from the previous games and next games to see if weather made a differnece
# use playwright to help cache and not use up all requests - run over time every x amount of mins
# check how close to international break the game is and if that has an effect on the outcome
# use different ML models and compare the outcomes
# scrape more data from the game that will allow for more training
# create a bet using odds and decide how safe the bet is using the ML
# use R
# google datasets - kaggle