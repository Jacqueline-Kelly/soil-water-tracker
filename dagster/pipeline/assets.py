from datetime import datetime, timedelta, timezone
from dagster import (
  asset,
  AssetExecutionContext,
)
from influxdb_client import Point
from .resources import (
  PostgresResource,
  ServiceAPIResource,
  InfluxDBResource
)

MAX_DEPTH_IN = 20
PST = timezone(timedelta(hours=-8))
STATE = 'CA'
LOOKBACK_PERIOD = '-24'

# This asset retrieve the latest set of stations for the SCAN and SNOTEL networks. These networks will not change often.
# On an initial run, when the database is emtpy, this asset seeds the stations table and creates the linkings to soil polygons
# If a new station is brought online in the future, this asset will catch it and insert it to the database.
@asset
def stations(context: AssetExecutionContext, service_api: ServiceAPIResource, postgres: PostgresResource) -> list[dict]:
  all_stations = []
  for station in service_api.get_stations(state=STATE):
    station_elements = [s for s in station.get("stationElements", []) if (s["durationName"] == "HOURLY") and (s["elementCode"] == "SMS")]
    depths = sorted({abs(int(element["heightDepth"])) for element in station_elements if abs(int(element["heightDepth"])) <= MAX_DEPTH_IN})
    if not depths:
      continue

    all_stations.append({
      "triplet": station["stationTriplet"],
      "external_station_id": station["stationId"],
      "state": station["stateCode"],
      "network_code": station["networkCode"],
      "name": station["name"],
      "elevation_ft": station["elevation"],
      "latitude": station["latitude"],
      "longitude": station["longitude"],
      "probe_depths": depths,
    })
  context.log.info(f"Returned {len(all_stations)} stations from search.")

  with postgres.get_conn() as conn:
    with conn.cursor() as cur:
      cur.execute("SELECT external_station_id, network_code FROM stations WHERE state = %s", [STATE])
      existing_stations = { (row["external_station_id"], row["network_code"]) for row in cur.fetchall() }
      new_stations = [s for s in all_stations if (s["external_station_id"], s["network_code"]) not in existing_stations]

      cur.executemany("""
        INSERT INTO stations (external_station_id, state, network_code, name, elevation_ft, probe_depths, geometry)
        VALUES (
          %(external_station_id)s, %(state)s, %(network_code)s, %(name)s, %(elevation_ft)s, %(probe_depths)s,
          ST_SetSRID(ST_MakePoint(%(longitude)s, %(latitude)s), 4326)
        )
        ON CONFLICT (state, external_station_id, network_code) DO NOTHING;
      """, new_stations)

      cur.execute("""
        INSERT INTO station_soil_polygon (station_id, soil_polygon_id)
        SELECT DISTINCT ON (s.id) s.id, p.id
        FROM stations s
        JOIN soil_polygons p ON ST_Intersects(p.geometry, s.geometry)
        WHERE NOT EXISTS (
          SELECT 1 FROM station_soil_polygon ssp WHERE ssp.station_id = s.id
        )
        ORDER BY s.id, p.id
        ON CONFLICT (station_id) DO NOTHING;
      """)

  context.log.info(f"Found {len(new_stations)} new stations.")
  return all_stations

# This asset queries all available data from the lookback period to now for stations in the SCAN & SNOTEL networks
# The values are stored in influx using station triplet & probe depth as the tags
# Both the SNOTEL and SCAN networks report in PST year round. Influx stores times in UTC
# The station is updated in the postgis table with the last sms point reported & its time for any of the probe depths,
#   if one is greater than the currently stored last recorded time.
@asset
def sensors(context: AssetExecutionContext,
            stations: list[dict],
            service_api: ServiceAPIResource,
            postgres: PostgresResource,
            influxdb: InfluxDBResource
          ) -> None:
  tracked = { s["triplet"] for s in stations }
  sensor_data = service_api.get_awdb_data(begin_date=LOOKBACK_PERIOD, end_date=0)

  points = []
  updates = []

  for s in sensor_data:
    triplet = s["stationTriplet"]
    if triplet not in tracked:
      continue

    latest_value = {}
    latest_time = {}

    for r in s.get("data", []):
      depth = abs(int(r["stationElement"]["heightDepth"]))
      if depth > MAX_DEPTH_IN:
        continue

      for reading in r.get("values", []):
        value = reading.get("value")
        if value is None:
          continue

        time = datetime.fromisoformat(reading["date"]).replace(tzinfo=PST)

        point = Point("soil")
        point.tag("station_triplet", triplet)
        point.tag("depth_in", depth)
        point.field("sms", float(value))
        point.time(time)
        points.append(point)

        if depth not in latest_time or time > latest_time[depth]:
          latest_time[depth] = time
          latest_value[depth] = value

    if not latest_value:
      continue

    station_id, state, network = triplet.split(":")
    updates.append({
      "last_sms": sum(latest_value.values()) / len(latest_value),
      "last_reading_at": max(latest_time.values()),
      "station_id": station_id,
      "state": state,
      "network": network,
    })

  influxdb.write(points)

  with postgres.get_conn() as conn:
    with conn.cursor() as cur:
      cur.executemany("""
        UPDATE stations
        SET last_sms = %(last_sms)s, last_reading_at = %(last_reading_at)s
        WHERE external_station_id = %(station_id)s
          AND state = %(state)s
          AND network_code = %(network)s
          AND last_reading_at IS NULL OR last_reading_at <= %(last_reading_at)s
      """, updates)

  context.log.info("Finished")
