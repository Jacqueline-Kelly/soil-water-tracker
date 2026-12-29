import os
from contextlib import asynccontextmanager
from datetime import date, timedelta

from fastapi import Depends, FastAPI, HTTPException, Query
from influxdb_client import InfluxDBClient
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

influx = InfluxDBClient(
  url=os.environ["INFLUXDB_HOST"],
  token=os.environ["INFLUXDB_TOKEN"],
  org=os.environ["INFLUXDB_ORG"],
  timeout=5000,
)

pool = ConnectionPool(
  kwargs={
    "host": os.environ["SOIL_DB_HOST"],
    "port": os.environ["SOIL_DB_PORT"],
    "dbname": os.environ["SOIL_DB_NAME"],
    "user": os.environ["SOIL_POSTGRES_SERVER_USER"],
    "password": os.environ["SOIL_POSTGRES_SERVER_PASSWORD"],
    "row_factory": dict_row,
    "connect_timeout": 5,
  },
  timeout=5,
  open=False,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
  pool.open()
  yield
  pool.close()
  influx.close()

def get_conn():
  with pool.connection() as conn:
    yield conn

app = FastAPI(lifespan=lifespan)

@app.get("/stations/{triplet}/history")
def get_history(triplet: str, begin_date: date, end_date: date, conn=Depends(get_conn)):
  days = (end_date - begin_date).days + 1
  if days < 1 or days > 7:
    raise HTTPException(status_code=400, detail="Date range must be 1 to 7 days")

  try:
    external_station_id, state, network_code = triplet.split(":")
  except ValueError:
    raise HTTPException(status_code=400, detail="Use id:state:network")

  sql = """
    SELECT p.pwp_pct, p.awc_pct
    FROM stations s
    JOIN station_soil_polygon sp ON sp.station_id = s.id
    JOIN soil_polygons p ON p.id = sp.soil_polygon_id
    WHERE s.external_station_id = %s
      AND s.state = %s
      AND s.network_code = %s
  """
  soil = conn.execute(sql, (external_station_id, state, network_code)).fetchone()

  if soil is None:
    raise HTTPException(status_code=404)

  flux = f"""
    from(bucket: "{os.environ["INFLUXDB_BUCKET"]}")
      |> range(start: {begin_date}, stop: {end_date + timedelta(days=1)})
      |> filter(fn: (r) => r._measurement == "soil" and r._field == "sms")
      |> filter(fn: (r) => r.station_triplet == "{triplet}")
      |> group()
      |> sort(columns: ["_time"])
  """

  depths_by_time = {}
  for table in influx.query_api().query(flux):
    for record in table.records:
      print(f"record: {record}", flush=True)
      time = record.get_time()

      if time not in depths_by_time:
        depths_by_time[time] = {}

      depths_by_time[time][record["depth_in"]] = record.get_value()

  history = []
  for time, depths in depths_by_time.items():
    average = sum(depths.values()) / len(depths)
    paw_pct = None
    if soil["awc_pct"]:
      paw_pct = (average - soil["pwp_pct"]) / soil["awc_pct"] * 100
    history.append({ "time": time, "paw_pct": paw_pct, "sms_by_depth": depths })

  return history


@app.get("/stations/{triplet}")
def get_station(triplet: str, conn=Depends(get_conn)):
  external_station_id, state, network_code = triplet.split(":")
  try:
    external_station_id, state, network_code = triplet.split(":")
  except ValueError:
    raise HTTPException(status_code=400, detail="Use id:state:network")

  sql = """
    SELECT s.name,
      s.last_reading_at,
      s.last_sms,
      (s.last_sms - p.pwp_pct) / NULLIF(p.awc_pct, 0) * 100 AS paw_pct
    FROM stations s
    JOIN station_soil_polygon sp ON sp.station_id = s.id
    JOIN soil_polygons p ON p.id = sp.soil_polygon_id
    WHERE s.external_station_id = %s
      AND s.state = %s
      AND s.network_code = %s
  """
  station = conn.execute(sql, (external_station_id, state, network_code)).fetchone()

  if station is None:
    raise HTTPException(status_code=404)

  return station

@app.get("/stations")
def get_stations_in_bbox(
  min_lon: float = -124.409591,
  min_lat: float = 32.534156,
  max_lon: float = -114.131211,
  max_lat: float = 42.009518,
  conn=Depends(get_conn),
):
  if not (-180 <= min_lon < max_lon <= 180 and -90 <= min_lat < max_lat <= 90):
    raise HTTPException(
      status_code=400,
      detail="Longitude must be -180 to 180, latitude -90 to 90",
    )

  sql = """
    SELECT
      CONCAT_WS(':', external_station_id, state, network_code) AS triplet,
      s.external_station_id,
      s.state,
      s.network_code,
      s.name,
      ST_X(s.geometry) AS lon,
      ST_Y(s.geometry) AS lat,
      s.last_reading_at,
      s.last_sms,
      (s.last_sms - p.pwp_pct) / NULLIF(p.awc_pct, 0) * 100 AS paw_pct
    FROM stations s
    JOIN station_soil_polygon sp ON sp.station_id = s.id
    JOIN soil_polygons p ON p.id = sp.soil_polygon_id
    WHERE ST_Intersects(s.geometry, ST_MakeEnvelope(%s, %s, %s, %s, 4326))
  """
  return conn.execute(sql, (min_lon, min_lat, max_lon, max_lat)).fetchall()
