import sqlite3
from pathlib import Path


# ============================================================
# DATABASE PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "clinical_ai.db"


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


# ============================================================
# CHECK DATABASE
# ============================================================

def check_database():

    if not DB_PATH.exists():
        return {
            "status": "error",
            "message": "Database file not found",
            "path": str(DB_PATH)
        }

    try:

        conn = get_connection()
        cursor = conn.cursor()

        tables = [
            "patients",
            "conditions",
            "encounters",
            "medications",
            "observations"
        ]

        counts = {}

        for table in tables:

            try:
                cursor.execute(
                    f"SELECT COUNT(*) FROM {table}"
                )

                counts[table] = cursor.fetchone()[0]

            except Exception:
                counts[table] = 0

        conn.close()

        return {
            "status": "connected",
            "database": DB_PATH.name,
            "path": str(DB_PATH),
            "tables": counts
        }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e),
            "path": str(DB_PATH)
        }


# ============================================================
# GET ALL PATIENTS
# ============================================================

def get_all_patients():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("SELECT * FROM patients")

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()


# ============================================================
# GET PATIENT
# ============================================================

def get_patient(patient_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            SELECT *
            FROM patients
            WHERE patient_id = ?
            """,
            (patient_id,)
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return dict(row)

    finally:

        conn.close()


# ============================================================
# GET TABLE COLUMNS
# ============================================================

def get_columns(table_name):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            f"PRAGMA table_info({table_name})"
        )

        rows = cursor.fetchall()

        return [row["name"] for row in rows]

    finally:

        conn.close()


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 70)
    print("CLINICAL AI DATABASE TEST")
    print("=" * 70)

    print()

    print("Database:")
    print(DB_PATH)

    print()

    health = check_database()

    print("Database health:")
    print(health)

    print()

    print("Database statistics:")

    for table, count in health.get("tables", {}).items():

        print(
            f"{table:<20}: {count:,} rows"
        )

    print()

    print("=" * 70)