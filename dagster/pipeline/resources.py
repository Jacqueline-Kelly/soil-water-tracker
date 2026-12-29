# https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/
from dagster import ConfigurableResource
import psycopg
from psycopg.rows import dict_row
import requests

from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS


class PostgresResource(ConfigurableResource):
  host: str
  port: int = 5432
  database: str
  user: str
  password: str

  def get_conn(self) -> psycopg.Connection:
    return psycopg.connect(
      host=self.host,
      port=self.port,
      dbname=self.database,
      user=self.user,
      password=self.password,
      row_factory=dict_row,
    )

class ServiceAPIResource(ConfigurableResource):
  service_url: str = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1"
  service: str = "awdb"
  # config: dict = { "sensor_depths": [2, 4, 8, 20] }

  def get_awdb_data(
      self,
      begin_date: str,
      end_date: str,
      state: str = 'CA',
      element: str = "SMS",
      networks: tuple = ("SCAN", "SNTL"),
      duration: str = "HOURLY",
      # height_depth: int = 20,
      return_flags: bool = True
  ) -> list[dict]:
    station_triplets = ",".join(f"*:{state}:{network}" for network in networks)
    # elements = ",".join([f"{element}:-{depth}" for depth in self.config["sensor_depths"] if depth <= height_depth])
    elements = f"{element}:*"
    params = {
      "beginDate": begin_date,
      "endDate": end_date,
      "stationTriplets": station_triplets,
      "elements": elements,
      "duration": duration,
      "returnFlags": "true" if return_flags else "false",
    }
    res = requests.get(f"{self.service_url}/data", params=params, timeout=120)
    res.raise_for_status()
    return res.json()

  def get_stations(
      self,
      state: str = "CA",
      networks: tuple = ("SCAN", "SNTL"),
      element: str = "SMS",
      durations: tuple = ("HOURLY",)
  ) -> list[dict]:
    station_triplets = ",".join(f"*:{state}:{network}" for network in networks)
    elements = f"{element}:*"
    durations_ = ",".join((durations))
    params = {
      "stationTriplets": station_triplets,
      "elements": elements,
      "durations": durations_,
      "returnStationElements": "true",
      "activeOnly": "true",
    }
    res = requests.get(f"{self.service_url}/stations", params=params, timeout=120)
    res.raise_for_status()
    return res.json()

class InfluxDBResource(ConfigurableResource):
  url: str
  token: str
  org: str
  bucket: str

  def write(self, points: list[Point]):
    with InfluxDBClient(url=self.url, token=self.token, org=self.org) as client:
      client.write_api(write_options=SYNCHRONOUS).write(bucket=self.bucket, record=points)
