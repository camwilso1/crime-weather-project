# crime_api.py  (Detroit RMS Crime Incidents version)
import requests
from datetime import datetime

from database import insert_crime_record

BASE_URL = "https://services2.arcgis.com/qvkbeam7Wirps6zC/ArcGIS/rest/services/RMS_Crime_Incidents/FeatureServer/0/query"


def fetch_crime_data(limit: int = 25, offset: int = 0):
    """
    Fetch up to `limit` crime incidents from Detroit's RMS Crime Incidents API.

    Uses ArcGIS FeatureServer query parameters:
      - where: filter for rows (currently 1=1 for all)
      - outFields: * (all fields)
      - f: json
      - resultOffset: pagination start
      - resultRecordCount: number of records to return

    We keep limit <= 25 to satisfy the project constraint that you only
    store up to 25 items per run in the database.
    """
    if limit > 25:
        raise ValueError("limit must be <= 25 to satisfy project constraints")

    params = {
        "where": "1=1",              # later you can filter by date/offense if you want
        "outFields": "*",
        "f": "json",
        "resultOffset": offset,
        "resultRecordCount": limit,
    }

    resp = requests.get(BASE_URL, params=params)
    resp.raise_for_status()
    data = resp.json()

    features = data.get("features", [])
    crime_list = []

    for feature in features:
        attrs = feature.get("attributes", {})

        crime_id = attrs.get("crime_id") or attrs.get("incident_entry_id")
        offense_category = attrs.get("offense_category") or "Unknown"
        neighborhood = attrs.get("neighborhood") or attrs.get("police_precinct") or "Unknown"
        latitude = attrs.get("latitude")
        longitude = attrs.get("longitude")

        # incident_occurred_at is a timestamp in milliseconds since epoch
        ts_ms = attrs.get("incident_occurred_at")
        if ts_ms is not None:
            dt = datetime.utcfromtimestamp(ts_ms / 1000.0)
            date_str = dt.strftime("%Y-%m-%d")
        else:
            date_str = None

        if crime_id is None:
            continue

        crime_dict = {
            "crime_external_id": str(crime_id),
            "date": date_str,
            "crime_type": offense_category,
            "neighborhood": neighborhood,
            "latitude": float(latitude) if latitude is not None else None,
            "longitude": float(longitude) if longitude is not None else None,
        }

        crime_list.append(crime_dict)

    return crime_list


def store_crime_to_db(crime_list):
    """
    Insert each crime record into the Crime table.

    The database layer (insert_crime_record) will:
      - ensure crime_type and neighborhood go through lookup tables (no duplicate strings)
      - use INSERT OR IGNORE on the unique crime_external_id to avoid duplicates
    """
    for c in crime_list:
        insert_crime_record(c)


if __name__ == "__main__":
    from database import init_db
    init_db()

    for offset in [0, 25, 50, 75, 100]:
        crimes = fetch_crime_data(limit=25, offset=offset)
        store_crime_to_db(crimes)
        print(f"Offset {offset}: inserted {len(crimes)} rows.")
