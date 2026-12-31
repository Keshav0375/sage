"""Run a command from backend/ with the unit TEST_ENV and the probe database.

PROBE_DB (default probe), PROBE_USER (default postgres), PROBE_PORT.
"""

import os
import sys

sys.path.insert(0, os.getcwd())
from tests.conftest import TEST_ENV  # noqa: E402

env = dict(os.environ)
env.update(TEST_ENV)
user = os.environ.get("PROBE_USER", "postgres")
env.update(
    DB_HOST="127.0.0.1",
    DB_PORT=os.environ["PROBE_PORT"],
    DB_NAME=os.environ.get("PROBE_DB", "probe"),
    DB_USER=user,
    DB_PASSWORD="probe" if user == "postgres" else TEST_ENV[f"{user.upper()}_PASSWORD"],
)
if os.environ.get("PROBE_VALKEY_URL"):
    env["VALKEY_URL"] = os.environ["PROBE_VALKEY_URL"]
os.execvpe(sys.argv[1], sys.argv[1:], env)
