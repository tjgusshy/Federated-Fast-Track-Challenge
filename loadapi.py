import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

load_dotenv()

CSV_FILE = Path(__file__).with_name(
    "top_5_leagues_and_ucl_previous_season.csv"
)
TABLE_NAME = "football_fixtures"

user = os.getenv("POSTGRES_USER")
password = os.getenv("POSTGRES_DB_PASSWORD")
host = os.getenv("POSTGRES_HOST")
port_value = os.getenv("POSTGRES_PORT")
database = os.getenv("POSTGRES_DB")

missing_settings = [
    name
    for name, value in {
        "POSTGRES_USER": user,
        "POSTGRES_DB_PASSWORD": password,
        "POSTGRES_HOST": host,
        "POSTGRES_PORT": port_value,
        "POSTGRES_DB": database,
    }.items()
    if not value
]

if missing_settings:
    raise RuntimeError(
        "Missing database settings in .env: "
        + ", ".join(missing_settings)
    )

port = int(port_value)


def get_connection():
    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=user,
        password=password,
        host=host,
        port=port,
        database=database,
    )
    return create_engine(connection_url)


def load_fixtures():
    if not CSV_FILE.exists():
         raise FileNotFoundError(f"CSV file not found: {CSV_FILE}")

    fixtures = pd.read_csv(CSV_FILE)

    if fixtures.empty:
        raise ValueError(f"CSV file contains no rows: {CSV_FILE}")

    # Store the API timestamp as a database-friendly UTC datetime.
    fixtures["date"] = pd.to_datetime(
        fixtures["date"],
        errors="coerce",
        utc=True,
    )

    engine = get_connection()
    try:
        with engine.begin() as connection:
            fixtures.to_sql(
                TABLE_NAME,
                con=connection,
                if_exists="replace",
                index=False,
                chunksize=500,
                method="multi",
            )
    finally:
        engine.dispose()

    print(
        f"Loaded {len(fixtures)} rows into "
        f"{database}.{TABLE_NAME}."
    )


if __name__ == "__main__":

    try:
        load_fixtures()

    except Exception as ex:
        print("Data load failed:\n", ex)
