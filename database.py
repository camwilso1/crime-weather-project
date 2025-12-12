# database.py
import sqlite3
from pathlib import Path

DB_PATH = Path("weather_crime.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    """Create all tables if they don't exist."""
    conn = get_connection()
    cur = conn.cursor()

    # Weather condition lookup (avoids duplicate strings)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS WeatherCondition (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );
    """)

    # Weather data (one row per date)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Weather (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            avg_temp REAL,
            high_temp REAL,
            low_temp REAL,
            humidity REAL,
            weather_condition_id INTEGER,
            precipitation REAL,
            FOREIGN KEY (weather_condition_id) REFERENCES WeatherCondition(id)
        );
    """)

    # Crime type lookup
    cur.execute("""
        CREATE TABLE IF NOT EXISTS CrimeType (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );
    """)

    # Neighborhood lookup
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Neighborhood (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );
    """)

    # Crime incidents
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Crime (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crime_external_id TEXT UNIQUE,
            date TEXT,
            crime_type_id INTEGER,
            neighborhood_id INTEGER,
            latitude REAL,
            longitude REAL,
            FOREIGN KEY (crime_type_id) REFERENCES CrimeType(id),
            FOREIGN KEY (neighborhood_id) REFERENCES Neighborhood(id)
        );
    """)

    conn.commit()
    conn.close()


# -------------------------------------------------
# CAP TABLE SIZE (max 25 newest records)
# -------------------------------------------------

def cap_weather_table():
    """Delete older weather records, keeping newest 25."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        DELETE FROM Weather
        WHERE id NOT IN (
            SELECT id FROM Weather ORDER BY id DESC LIMIT 25
        );
    """)
    conn.commit()
    conn.close()


def cap_crime_table():
    """Delete older crime records, keeping newest 25."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        DELETE FROM Crime
        WHERE id NOT IN (
            SELECT id FROM Crime ORDER BY id DESC LIMIT 25
        );
    """)
    conn.commit()
    conn.close()


# -------------------------------------------------
# GET / CREATE LOOKUP VALUES
# -------------------------------------------------

def get_or_create_weather_condition(name: str) -> int:
    name = name.strip()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO WeatherCondition (name) VALUES (?);", (name,))
    conn.commit()
    cur.execute("SELECT id FROM WeatherCondition WHERE name = ?;", (name,))
    condition_id = cur.fetchone()[0]
    conn.close()
    return condition_id


def get_or_create_crime_type(name: str) -> int:
    name = name.strip()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO CrimeType (name) VALUES (?);", (name,))
    conn.commit()
    cur.execute("SELECT id FROM CrimeType WHERE name = ?;", (name,))
    crime_type_id = cur.fetchone()[0]
    conn.close()
    return crime_type_id


def get_or_create_neighborhood(name: str) -> int:
    name = name.strip()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO Neighborhood (name) VALUES (?);", (name,))
    conn.commit()
    cur.execute("SELECT id FROM Neighborhood WHERE name = ?;", (name,))
    neighborhood_id = cur.fetchone()[0]
    conn.close()
    return neighborhood_id


# -------------------------------------------------
# INSERT FUNCTIONS 
# -------------------------------------------------

def insert_weather_record(weather_dict: dict):
    """Inserts weather data and maintains a max of 25 rows."""
    condition_id = get_or_create_weather_condition(weather_dict["weather_main"])

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT OR IGNORE INTO Weather
            (date, avg_temp, high_temp, low_temp, humidity, weather_condition_id, precipitation)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """, (
        weather_dict["date"],
        weather_dict["avg_temp"],
        weather_dict["high_temp"],
        weather_dict["low_temp"],
        weather_dict["humidity"],
        condition_id,
        weather_dict.get("precipitation"),
    ))
    conn.commit()
    conn.close()

    cap_weather_table()  # Enforce 25-row limit


def insert_crime_record(crime_dict: dict):
    """Inserts crime data and maintains a max of 25 rows."""
    crime_type_id = get_or_create_crime_type(crime_dict["crime_type"])
    neighborhood_id = get_or_create_neighborhood(crime_dict["neighborhood"])

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT OR IGNORE INTO Crime
            (crime_external_id, date, crime_type_id, neighborhood_id, latitude, longitude)
        VALUES (?, ?, ?, ?, ?, ?);
    """, (
        crime_dict["crime_external_id"],
        crime_dict["date"],
        crime_type_id,
        neighborhood_id,
        crime_dict.get("latitude"),
        crime_dict.get("longitude"),
    ))
    conn.commit()
    conn.close()

    cap_crime_table()  # Enforce 25-row limit


# -------------------------------------------------
# CLEANUP FUNCTIONS 
# -------------------------------------------------

def clean_lookup_table(table_name, ref_table, ref_column):
    """
    Normalizes lookup names and removes duplicates.
    Example:
        clean_lookup_table("WeatherCondition", "Weather", "weather_condition_id")
    """
    conn = get_connection()
    cur = conn.cursor()

    # 1) Normalize names: lowercase + trim whitespace
    cur.execute(f"""
        UPDATE {table_name}
        SET name = LOWER(TRIM(name));
    """)
    conn.commit()

    # 2) Find duplicates
    cur.execute(f"""
        SELECT name, MIN(id) as keep_id
        FROM {table_name}
        GROUP BY name
        HAVING COUNT(*) > 1;
    """)
    duplicates = cur.fetchall()

    # 3) Merge duplicates
    for name, keep_id in duplicates:
        cur.execute(f"SELECT id FROM {table_name} WHERE name = ?;", (name,))
        all_ids = [row[0] for row in cur.fetchall()]
        ids_to_delete = [i for i in all_ids if i != keep_id]

        # Update references
        for old_id in ids_to_delete:
            cur.execute(f"""
                UPDATE {ref_table}
                SET {ref_column} = ?
                WHERE {ref_column} = ?;
            """, (keep_id, old_id))

        # Delete the duplicate lookup rows
        cur.executemany(
            f"DELETE FROM {table_name} WHERE id = ?;",
            [(i,) for i in ids_to_delete]
        )

    conn.commit()
    conn.close()


def clean_all_lookup_tables():
    """Run a full cleanup across all lookup tables."""
    clean_lookup_table("WeatherCondition", "Weather", "weather_condition_id")
    clean_lookup_table("CrimeType", "Crime", "crime_type_id")
    clean_lookup_table("Neighborhood", "Crime", "neighborhood_id")
    print("Lookup tables cleaned.")
