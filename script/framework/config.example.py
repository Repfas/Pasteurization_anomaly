import os
from pathlib import Path

##GLOBAL PATHS
project_root = Path(__file__).resolve().parents[1]  # script/
repo_root = project_root.parent
os.environ['DBT_PROJECT_PATH'] = str(project_root / "dbt")
os.environ['SOURCE_DIR'] = str(repo_root / "data" / "source")
os.environ['EVALUATION_DIR'] = str(repo_root / "data" / "evaluation")
os.environ['REFERENCE_DIR'] = str(repo_root / "data" / "reference")

##CLICKHOUSE
os.environ['CLICKHOUSE_HOST'] = 'localhost'
os.environ['CLICKHOUSE_PORT'] = '8123'
os.environ['CLICKHOUSE_USER'] = 'admin'
os.environ['CLICKHOUSE_PASSWORD'] = 'change_me'

##CLICKHOUSE_READONLY
os.environ['CLICKHOUSE_READONLY_USER'] = 'app_readonly'
os.environ['CLICKHOUSE_READONLY_PASSWORD'] = 'change_me_too'

##GEMINI
os.environ['GEMINI_API_KEY'] = 'your_key_here'
