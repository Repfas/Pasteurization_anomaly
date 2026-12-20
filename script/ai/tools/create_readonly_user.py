"""One-off setup: create the read-only ClickHouse user that the chatbox logs in with.

Run with: python -m ai.tools.create_readonly_user
It connects as the admin user and takes the read-only name and password from
os.environ (framework/config.py), so both always match. Nothing is printed
about the password.
"""

import os
import re

from framework.connection import get_client


def main():
    client = get_client()  # admin user

    user = os.environ["CLICKHOUSE_READONLY_USER"].strip()
    password = os.environ["CLICKHOUSE_READONLY_PASSWORD"].strip()
    if not re.fullmatch(r"\w+", user):
        raise ValueError("CLICKHOUSE_READONLY_USER may only contain letters, digits and _")
    quoted = password.replace("\\", "\\\\").replace("'", "\\'")

    try:
        client.command(f"CREATE USER IF NOT EXISTS {user}")
        client.command(f"ALTER USER {user} IDENTIFIED BY '{quoted}' SETTINGS readonly = 1")
        client.command(f"GRANT SELECT ON l3_mart.* TO {user}")
    except Exception as e:
        # the server may echo the statement back, so hide the password
        raise SystemExit(str(e).replace(quoted, "***")) from None

    get_client(readonly=True).query("SELECT count() FROM l3_mart.efficiency_monitoring_dmart")
    print(f"OK: {user} can log in and read l3_mart")


if __name__ == "__main__":
    main()
