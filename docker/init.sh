#!/bin/sh
# Runs once before the apps start: the data if it is missing, then the read-only user.
set -e

if python -c "
import sys
from framework.connection import get_client
client = get_client()
tables = ['process_safety_dmart', 'product_quality_dmart', 'efficiency_monitoring_dmart']
sys.exit(0 if all(client.command(f'EXISTS TABLE l3_mart.{t}') for t in tables) else 1)
"; then
    echo "Data already there, pipeline skipped."
else
    echo "First start: running the whole pipeline, this takes a while..."
    python -m framework.dbt_cli parse
    cd /app/script/orchestration
    dagster job execute -m orchestration.definitions -j process_pasteurization
fi

# after the pipeline: its login test reads l3_mart, which must exist first
python -m ai.tools.create_readonly_user
