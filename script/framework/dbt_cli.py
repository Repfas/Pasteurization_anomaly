"""Run dbt with the settings from framework/config.py.

Usage: python -m framework.dbt_cli run --select dim_time
"""

import os
import subprocess
import sys

from framework import config  # noqa: F401  (importing it fills os.environ)


def main() -> None:
    project = os.environ["DBT_PROJECT_PATH"]
    command = ["dbt", *sys.argv[1:], "--project-dir", project, "--profiles-dir", project]
    sys.exit(subprocess.call(command))


if __name__ == "__main__":
    main()
