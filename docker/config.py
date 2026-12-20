"""Used only inside Docker, as framework/config.py.

Passwords, keys and hosts come from docker-compose.yml, so only paths are set here.
"""
import os

os.environ["DBT_PROJECT_PATH"] = "/app/script/dbt"
os.environ["SOURCE_DIR"] = "/app/data/source"
os.environ["EVALUATION_DIR"] = "/app/data/evaluation"
os.environ["REFERENCE_DIR"] = "/app/data/reference"
