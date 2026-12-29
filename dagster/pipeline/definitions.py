from dagster import Definitions, EnvVar
from .schedules import sms_sensors_schedule
from .jobs import sms_sensors_job
from .assets import stations, sensors
from .resources import ServiceAPIResource, PostgresResource, InfluxDBResource


defs = Definitions(
  assets=[stations, sensors],
  resources={
    "postgres": PostgresResource(
      host=EnvVar("SOIL_DB_HOST"),
      port=EnvVar.int("SENSOR_POSTGRES_PORT"),
      database=EnvVar("SOIL_DB_NAME"),
      user=EnvVar("SOIL_POSTGRES_DAGSTER_USER"),
      password=EnvVar("SOIL_POSTGRES_DAGSTER_PASSWORD"),
    ),
    "influxdb": InfluxDBResource(
      url=EnvVar("INFLUXDB_URL"),
      org=EnvVar("INFLUXDB_ORG"),
      bucket=EnvVar("INFLUXDB_BUCKET"),
      token=EnvVar("INFLUXDB_TOKEN"),
    ),
    "service_api": ServiceAPIResource(),
  },
  jobs=[sms_sensors_job],
  schedules=[sms_sensors_schedule],
)
