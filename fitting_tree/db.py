"""
Oracle database connection and row fetching for F_Fitting_Structure.
Connection parameters are read from environment variables at runtime.
"""
import os

import oracledb


def get_connection():
    """Return an oracledb connection using env var credentials."""
    host = os.environ["DB_HOST"]
    port = int(os.environ.get("DB_PORT", 1521))
    user = os.environ["DB_USER"]
    password = os.environ["DB_PASSWORD"]
    service = os.environ["DB_SERVICE"]

    dsn = f"{host}:{port}/{service}"
    return oracledb.connect(user=user, password=password, dsn=dsn)


def fetch_rows(conn):
    """
    Fetch all rows from F_Fitting_Structure.

    Returns a list of dicts with lowercase column names, e.g.:
      [{"fittingstructureid": 1, "fit_position": "X", "l1_name": "Y", ...}, ...]
    """
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM F_Fitting_Structure")
    columns = [col[0].lower() for col in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    cursor.close()
    return rows
