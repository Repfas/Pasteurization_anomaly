from dagster import AssetSelection, ScheduleDefinition, define_asset_job

# the whole flow; each table waits until its upstream tables have succeeded
job = define_asset_job("process_pasteurization", selection=AssetSelection.all())

schedule = ScheduleDefinition(
    job=job,
    cron_schedule="0 6 * * *",
    execution_timezone="Asia/Jakarta",
)
