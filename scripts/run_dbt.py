import os
import sys
import subprocess

from pathlib import Path
from dotenv import load_dotenv
from psycopg2.extensions import parse_dsn


# Locate the project root
ROOT_DIR = Path(__file__).resolve().parent.parent

# Load database credentials
load_dotenv(ROOT_DIR / ".env")

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing from .env")


# Extract Neon connection details
credentials = parse_dsn(POSTGRES_DSN)

os.environ["DBT_HOST"] = credentials["host"]
os.environ["DBT_USER"] = credentials["user"]
os.environ["DBT_ENV_SECRET_PASSWORD"] = credentials["password"]
os.environ["DBT_PORT"] = credentials.get("port", "5432")
os.environ["DBT_DATABASE"] = credentials["dbname"]


# Locate dbt project
DBT_PROJECT_DIR = ROOT_DIR / "dbt_portfoliopulse"


# Get dbt command
command = sys.argv[1:] or ["debug"]

# Execute dbt
try:
    subprocess.run(
        [
            "dbt",
            *command,
            "--project-dir",
            str(DBT_PROJECT_DIR),
            "--profiles-dir",
            str(DBT_PROJECT_DIR)
        ],
        check=True,
        cwd=ROOT_DIR
    )

except subprocess.CalledProcessError as error:
    print(f"\ndbt command failed with exit code: {error.returncode}")
    sys.exit(error.returncode)

except KeyboardInterrupt:
    print("\ndbt execution cancelled.")
    sys.exit(1)