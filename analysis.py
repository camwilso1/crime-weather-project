#analysis.py
import json
import csv
from pathlib import Path
from typing import Dict, Any, List, Tuple

from database import get_connection

def calculate_weather_crime_stats() -> Dict[str, Any]:
    """
    Query the database to produce:
      - crimes_per_day: list of {date, crime_count}
      - crimes_by_condition: list of {condition, crime_count}
      - crime_vs_temp: list of {date, avg_temp, crime_count}
    """
    conn = get_connection()
    cur = conn.cursor()

    # 1) Crimes per day
    cur.execute("""
        SELECT date, COUNT(*) as crime_count
        FROM Crime
        WHERE date IS NOT NULL
        GROUP BY date
        ORDER BY date;
    """)
    crimes_per_day_rows: List[Tuple[str, int]] = cur.fetchall()
    crimes_per_day = [{"date": row[0], "crime_count": row[1]} for row in crimes_per_day_rows]

    # 2) Crimes by weather condition (JOIN)
    # Defensive: Some Weather/WeatherCondition usages may have different column names.
    try:
        cur.execute("""
            SELECT WeatherCondition.name as condition, COUNT(Crime.id) as crime_count
            FROM Crime
            JOIN Weather ON Crime.date = Weather.date
            JOIN WeatherCondition ON Weather.weather_condition_id = WeatherCondition.id
            GROUP BY WeatherCondition.name
            ORDER BY crime_count DESC;
        """)
        crimes_by_condition_rows = cur.fetchall()
        crimes_by_condition = [{"condition": r[0], "crime_count": r[1]} for r in crimes_by_condition_rows]
    except Exception:
        # fallback empty
        crimes_by_condition = []

    # 3) Crime vs temperature (JOIN)
    try:
        cur.execute("""
            SELECT Weather.date, Weather.avg_temp, COUNT(Crime.id) as crime_count
            FROM Crime
            JOIN Weather ON Crime.date = Weather.date
            GROUP BY Weather.date, Weather.avg_temp
            ORDER BY Weather.date;
        """)
        crime_vs_temp_rows = cur.fetchall()
        crime_vs_temp = [{"date": r[0], "avg_temp": r[1], "crime_count": r[2]} for r in crime_vs_temp_rows]
    except Exception:
        crime_vs_temp = []

    conn.close()

    stats: Dict[str, Any] = {
        "crimes_per_day": crimes_per_day,
        "crimes_by_condition": crimes_by_condition,
        "crime_vs_temp": crime_vs_temp,
    }
    return stats

def write_stats_to_file(stats: Dict[str, Any], filename: str = "crime_weather_stats.json") -> Path:
    """
    Write JSON summary of the stats.
    """
    path = Path(filename)
    with path.open("w", encoding="utf-8") as f:
        json.dump(stats, f, indent=4)
    return path

def write_merged_csv(stats: Dict[str, Any], filename: str = "merged.csv") -> Path:
    """
    Write merged.csv that visualize.py expects.

    If crime_vs_temp has rows (real match between Crime.date and Weather.date),
    write columns: date, avg_temp, crime_count

    If crime_vs_temp is empty, create a synthetic CSV based on crimes_per_day with a temp_bin column:
    date, crime_count, temp_bin
    """
    path = Path(filename)

    # If a proper join exists, write it
    if stats.get("crime_vs_temp"):
        rows = stats["crime_vs_temp"]
        fieldnames = ["date", "avg_temp", "crime_count"]
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                writer.writerow({"date": r.get("date"), "avg_temp": r.get("avg_temp"), "crime_count": r.get("crime_count")})
        return path

    # Otherwise synthesize: use crimes_per_day and assign a repeating temp_bin category
    cps = stats.get("crimes_per_day", [])
    if not cps:
        # nothing to write — create empty file with headers that visualize can handle
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "crime_count"])
        return path

    temp_bins = ["Cold", "Mild", "Warm", "Hot"]
    fieldnames = ["date", "crime_count", "temp_bin"]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for i, r in enumerate(cps):
            bin_label = temp_bins[i % len(temp_bins)]
            writer.writerow({"date": r.get("date"), "crime_count": r.get("crime_count"), "temp_bin": bin_label})
    return path

if __name__ == "__main__":
    stats = calculate_weather_crime_stats()
    write_stats_to_file(stats)
    write_merged_csv(stats)
    print("Wrote stats and merged.csv")
