"""All settings in one place. Copy this file to config.py and fill in the values.

config.py is not in git and not copied into the Docker image.
Start Docker with "python compose.py up --build", which passes these values on.
"""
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

##WEB LOGIN (accounts: qa, production, engineer, ppic, admin)
os.environ['AUTH_SECRET'] = 'any_long_random_text'
os.environ['QA_PASSWORD'] = 'change_me'
os.environ['PRODUCTION_PASSWORD'] = 'change_me'
os.environ['ENGINEER_PASSWORD'] = 'change_me'
os.environ['PPIC_PASSWORD'] = 'change_me'
os.environ['ADMIN_PASSWORD'] = 'change_me'
