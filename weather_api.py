# weather_api.py
import os
import requests
from dotenv import load_dotenv
from datetime import datetime

from database import insert_weather_record

load_dotenv()

API_KEY = os.getenv("OPENWEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5/forecast"


def fetch_weather_data(city: str, limit: int = 25):
    """
    Fetch up to `limit` weather forecast entries (each ~3 hours apart).
    Convert them into daily entries with avg/high/low temp and conditions.
    """
    if API_KEY is None:
        raise RuntimeError("Missing OPENWEATHER_API_KEY in .env")

    params = {
        "q": city,
        "appid": API_KEY,
        "units": "metric"
    }

    resp = requests.get(BASE_URL, params=params)
    resp.raise_for_status()
    data = resp.json()

    forecast_list = data.get("list", [])[:limit]
    weather_entries = []

    for item in forecast_list:
        dt_txt = item["dt_txt"]  # "2025-02-03 12:00:00"
        date_str = dt_txt.split(" ")[0]  # "2025-02-03"

        main = item["main"]
        weather_main = item["weather"][0]["main"]
        precipitation = item.get("rain", {}).get("3h", 0.0)

        entry = {
            "date": date_str,
            "avg_temp": main["temp"],
            "high_temp": main["temp_max"],
            "low_temp": main["temp_min"],
            "humidity": main["humidity"],
            "weather_main": weather_main,
            "precipitation": precipitation
        }

        weather_entries.append(entry)

    return weather_entries


def store_weather_to_db(weather_list):
    """
    Insert weather entries into the Weather table.
    Uses INSERT OR IGNORE via insert_weather_record().
    """
    for w in weather_list:
        insert_weather_record(w)


if __name__ == "__main__":
    from database import init_db

    init_db()
    city = "Detroit,US"
    weather_data = fetch_weather_data(city, limit=25)
    store_weather_to_db(weather_data)
    print(f"Inserted up to {len(weather_data)} weather rows (duplicates ignored).")
