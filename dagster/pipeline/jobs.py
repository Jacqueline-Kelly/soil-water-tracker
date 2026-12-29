from dagster import AssetSelection, define_asset_job
from .assets import stations, sensors

sms_sensors_job = define_asset_job("sms_sensors_job", selection=AssetSelection.assets(stations, sensors))
