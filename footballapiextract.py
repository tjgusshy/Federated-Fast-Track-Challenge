import os
import requests
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

load_dotenv()

BASE_URL = "https://v3.football.api-sports.io/fixtures"

# The five major European domestic leagues plus the UEFA Champions League.
LEAGUES = {
    39: "Premier League",
    140: "La Liga",
    78: "Bundesliga",
    135: "Serie A",
    61: "Ligue 1",
    2: "UEFA Champions League",
}

# API-Football uses the starting year for a season.
# The Free plan currently supports seasons through 2024.
# 2024 represents the 2024/25 season.
SEASONS = [2024]

# Leave enough time between calls to avoid API throttling.
REQUEST_DELAY_SECONDS = 6
MAX_RATE_LIMIT_RETRIES = 3

api_key = os.getenv("API_FOOTBALL_KEY") or os.getenv("API_KEY")

if not api_key:
    raise RuntimeError(
        "Missing API key. Add API_FOOTBALL_KEY=your_key_here "
        "to the .env file."
    )

headers = {
    "x-apisports-key": api_key
}


def extract_fixtures(league_id, season):
    params = {
        "league": league_id,
        "season": season,
    }

    for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
        time.sleep(REQUEST_DELAY_SECONDS)
        response = requests.get(
            BASE_URL,
            headers=headers,
            params=params,
            timeout=30,
        )

        if response.status_code != 429:
            break

        if attempt == MAX_RATE_LIMIT_RETRIES:
            raise RuntimeError(
                "API rate limit reached after several retries. "
                "Check your API-Football quota and try again later."
            )

        retry_after = response.headers.get("Retry-After")
        wait_seconds = int(retry_after) if retry_after else 60
        print(
            f"Rate limit reached. Waiting {wait_seconds} seconds "
            f"before retry {attempt + 1}/{MAX_RATE_LIMIT_RETRIES}..."
        )
        time.sleep(wait_seconds)

    response.raise_for_status()
    data = response.json()

    api_errors = data.get("errors", {})
    if api_errors:
        raise RuntimeError(
            f"API error for league {league_id}, season {season}: "
            f"{api_errors}"
        )

    return data.get("response", [])


rows = []

for season in SEASONS:
    for league_id, competition_name in LEAGUES.items():
        print(f"Extracting {competition_name} {season}/{str(season + 1)[-2:]}...")

        fixtures = extract_fixtures(league_id, season)

        for item in fixtures:
            fixture = item["fixture"]
            league = item["league"]
            teams = item["teams"]
            goals = item["goals"]

            rows.append({
                "competition": competition_name,
                "fixture_id": fixture["id"],
                "date": fixture["date"],
                "venue": fixture.get("venue", {}).get("name"),
                "status": fixture["status"]["long"],
                "league_id": league["id"],
                "league_name": league["name"],
                "season": league["season"],
                "home_team": teams["home"]["name"],
                "away_team": teams["away"]["name"],
                "home_goals": goals["home"],
                "away_goals": goals["away"],
            })

df = pd.DataFrame(rows)
output_file = "top_5_leagues_and_ucl_previous_season.csv"
if df.empty:
    raise RuntimeError("The API returned no fixtures; CSV was not written.")

df.to_csv(output_file, index=False, encoding="utf-8")

print(f"Saved {len(df)} fixtures to {output_file}")

