# main.py
from database import init_db
from weather_api import fetch_weather_data, store_weather_to_db
from crime_api import fetch_crime_data, store_crime_to_db
from analysis import calculate_weather_crime_stats, write_stats_to_file, write_merged_csv
from visualize import visualize


def gather_weather():
    city = "Detroit,US"
    weather_list = fetch_weather_data(city, limit=25)
    store_weather_to_db(weather_list)
    print("Weather updated.")


def gather_crime():
    offsets = [0, 25, 50, 75]  # total 100 rows
    for offset in offsets:
        crimes = fetch_crime_data(limit=25, offset=offset)
        store_crime_to_db(crimes)
        print(f"Crime offset {offset}: inserted {len(crimes)} rows.")


def main():
    # initialize database
    init_db()

    print("Gathering weather data...")
    gather_weather()

    print("Gathering crime data...")
    gather_crime()

    print("Calculating stats...")
    stats = calculate_weather_crime_stats()
    write_stats_to_file(stats)

    print("Creating merged.csv...")
    write_merged_csv(stats)

    print("Creating visualizations...")
    visualize()

    print("All tasks complete.")


if __name__ == "__main__":
    main()
