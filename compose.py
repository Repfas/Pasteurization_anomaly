"""Docker Compose with the settings from framework/config.py, so no .env is needed.

Use it like "docker compose":
    python compose.py up --build
    python compose.py down
    python compose.py exec api python -m ai.eval.run_eval
"""
import subprocess
import sys

from framework import config  # noqa: F401  (importing it fills os.environ)

sys.exit(subprocess.call(["docker", "compose", *sys.argv[1:]]))
