from dagster import DefaultScheduleStatus, ScheduleDefinition
from .jobs import sms_sensors_job

sms_sensors_schedule = ScheduleDefinition(
  job=sms_sensors_job,
  cron_schedule="15 * * * *",
  default_status=DefaultScheduleStatus.STOPPED,
)
