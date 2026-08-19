import os
import sqlite3
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

EXCEL_FILE = os.path.join(
    BASE_DIR,
    "data",
    "common_patients_data.xlsx"
)

DB_FILE = os.path.join(
    BASE_DIR,
    "clinical_ai.db"
)


# ============================================================
# TABLE CONFIGURATION
# ============================================================

# IMPORTANT:
#
# patients:
#     Id = patient ID
#
# all other clinical tables:
#     PATIENT = patient ID
#
# Do NOT use encounters.Id as patient ID.
# encounters.Id is the encounter record ID.

TABLE_CONFIG = {
    "patients": {
        "patient_column": "Id"
    },

    "conditions": {
        "patient_column": "PATIENT"
    },

    "encounters": {
        "patient_column": "PATIENT"
    },

    "medications": {
        "patient_column": "PATIENT"
    },

    "observations": {
        "patient_column": "PATIENT"
    }
}


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def clean_column_name(column):
    """
    Clean Excel column names.
    """

    column = str(column).strip()

    # Replace spaces with underscores
    column = column.replace(" ", "_")

    # Remove problematic characters
    column = column.replace("/", "_")
    column = column.replace("-", "_")

    return column


def clean_dataframe(df):
    """
    Clean dataframe before inserting into SQLite.
    """

    # Clean column names
    df.columns = [
        clean_column_name(col)
        for col in df.columns
    ]

    # Replace NaN with None
    df = df.where(pd.notnull(df), None)

    return df


def find_patient_column(df, expected_column):
    """
    Find patient ID column safely.
    """

    # Exact match
    if expected_column in df.columns:
        return expected_column

    # Case-insensitive match
    for col in df.columns:

        if str(col).strip().lower() == expected_column.lower():
            return col

    return None


# ============================================================
# IMPORT ONE TABLE
# ============================================================

def import_table(
    connection,
    df,
    table_name,
    expected_patient_column
):

    print()
    print("=" * 65)
    print(f"IMPORTING: {table_name}")
    print("=" * 65)

    print(f"Original rows: {len(df)}")

    print(
        "Original columns:",
        list(df.columns)
    )

    # --------------------------------------------------------
    # Clean dataframe
    # --------------------------------------------------------

    df = clean_dataframe(df)

    # --------------------------------------------------------
    # Find patient column
    # --------------------------------------------------------

    patient_column = find_patient_column(
        df,
        expected_patient_column
    )

    if patient_column is None:

        print(
            f"ERROR: Patient ID column "
            f"'{expected_patient_column}' "
            f"not found in {table_name}"
        )

        print(
            "Available columns:",
            list(df.columns)
        )

        return False

    print(
        f"Patient ID column found: "
        f"{patient_column}"
    )

    # --------------------------------------------------------
    # Rename patient ID column to patient_id
    # --------------------------------------------------------

    if patient_column != "patient_id":

        df = df.rename(
            columns={
                patient_column: "patient_id"
            }
        )

    # --------------------------------------------------------
    # Convert patient ID to string
    # --------------------------------------------------------

    df["patient_id"] = (
        df["patient_id"]
        .astype(str)
        .str.strip()
    )

    # Remove accidental "nan"
    df.loc[
        df["patient_id"].isin(
            ["nan", "None", ""]
        ),
        "patient_id"
    ] = None

    # --------------------------------------------------------
    # Remove old table
    # --------------------------------------------------------

    cursor = connection.cursor()

    cursor.execute(
        f'DROP TABLE IF EXISTS "{table_name}"'
    )

    connection.commit()

    # --------------------------------------------------------
    # Insert dataframe
    # --------------------------------------------------------

    df.to_sql(
        table_name,
        connection,
        if_exists="replace",
        index=False
    )

    print(
        f"Imported {len(df)} rows "
        f"into '{table_name}'"
    )

    # --------------------------------------------------------
    # Patient ID statistics
    # --------------------------------------------------------

    unique_ids = (
        df["patient_id"]
        .dropna()
        .nunique()
    )

    print(
        f"Unique patient IDs: {unique_ids}"
    )

    return True


# ============================================================
# CREATE INDEXES
# ============================================================

def create_indexes(connection):

    print()
    print("=" * 65)
    print("CREATING INDEXES")
    print("=" * 65)

    cursor = connection.cursor()

    tables = [
        "patients",
        "conditions",
        "encounters",
        "medications",
        "observations"
    ]

    for table in tables:

        try:

            cursor.execute(
                f'''
                CREATE INDEX IF NOT EXISTS
                idx_{table}_patient_id
                ON "{table}"(patient_id)
                '''
            )

            print(
                f"Index created: "
                f"{table}.patient_id"
            )

        except Exception as e:

            print(
                f"Could not create index "
                f"for {table}: {e}"
            )

    connection.commit()


# ============================================================
# VERIFY DATABASE
# ============================================================

def verify_database(connection):

    print()
    print("=" * 65)
    print("DATABASE VERIFICATION")
    print("=" * 65)

    cursor = connection.cursor()

    tables = [
        "patients",
        "conditions",
        "encounters",
        "medications",
        "observations"
    ]

    for table in tables:

        try:

            cursor.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            )

            count = cursor.fetchone()[0]

            print(
                f"{table:<15}: {count} rows"
            )

        except Exception as e:

            print(
                f"{table:<15}: ERROR - {e}"
            )


# ============================================================
# VERIFY PATIENT IDS
# ============================================================

def verify_patient_ids(connection):

    print()
    print("=" * 65)
    print("PATIENT ID VERIFICATION")
    print("=" * 65)

    cursor = connection.cursor()

    # --------------------------------------------------------
    # Patients
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM patients
        """
    )

    patient_count = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT COUNT(DISTINCT patient_id)
        FROM patients
        """
    )

    unique_patient_count = cursor.fetchone()[0]

    print(
        f"Patient records       : "
        f"{patient_count}"
    )

    print(
        f"Unique patient IDs    : "
        f"{unique_patient_count}"
    )

    # --------------------------------------------------------
    # Show first 10 patient IDs
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT patient_id
        FROM patients
        LIMIT 10
        """
    )

    rows = cursor.fetchall()

    print()
    print("First 10 Patient IDs:")

    for row in rows:

        print(
            f"  {row[0]}"
        )


# ============================================================
# CROSS TABLE PATIENT ID CHECK
# ============================================================

def cross_table_check(connection):

    print()
    print("=" * 65)
    print("CROSS-TABLE PATIENT ID CHECK")
    print("=" * 65)

    cursor = connection.cursor()

    tables = [
        "conditions",
        "encounters",
        "medications",
        "observations"
    ]

    for table in tables:

        try:

            # Total unique IDs
            cursor.execute(
                f"""
                SELECT COUNT(DISTINCT patient_id)
                FROM "{table}"
                WHERE patient_id IS NOT NULL
                """
            )

            total_unique = cursor.fetchone()[0]

            # IDs that exist in patients table
            cursor.execute(
                f"""
                SELECT COUNT(DISTINCT t.patient_id)
                FROM "{table}" t
                INNER JOIN patients p
                    ON t.patient_id = p.patient_id
                WHERE t.patient_id IS NOT NULL
                """
            )

            matched = cursor.fetchone()[0]

            print()
            print(f"{table}:")

            print(
                f"  Unique patient IDs : "
                f"{total_unique}"
            )

            print(
                f"  Matched with patients: "
                f"{matched}"
            )

            if total_unique > 0:

                percentage = (
                    matched /
                    total_unique
                ) * 100

                print(
                    f"  Match percentage   : "
                    f"{percentage:.2f}%"
                )

        except Exception as e:

            print(
                f"{table}: ERROR - {e}"
            )


# ============================================================
# TEST ONE PATIENT
# ============================================================

def test_patient(connection):

    print()
    print("=" * 65)
    print("SAMPLE PATIENT DATA")
    print("=" * 65)

    cursor = connection.cursor()

    # Get first patient ID
    cursor.execute(
        """
        SELECT patient_id
        FROM patients
        LIMIT 1
        """
    )

    row = cursor.fetchone()

    if row is None:

        print("No patients found.")

        return

    patient_id = row[0]

    print(
        f"Testing Patient ID: {patient_id}"
    )

    print()

    # --------------------------------------------------------
    # Patient
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT *
        FROM patients
        WHERE patient_id = ?
        """,
        (patient_id,)
    )

    patient = cursor.fetchone()

    print(
        "Patient record:",
        "FOUND" if patient else "NOT FOUND"
    )

    # --------------------------------------------------------
    # Conditions
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM conditions
        WHERE patient_id = ?
        """,
        (patient_id,)
    )

    conditions = cursor.fetchone()[0]

    print(
        f"Conditions: {conditions}"
    )

    # --------------------------------------------------------
    # Encounters
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM encounters
        WHERE patient_id = ?
        """,
        (patient_id,)
    )

    encounters = cursor.fetchone()[0]

    print(
        f"Encounters: {encounters}"
    )

    # --------------------------------------------------------
    # Medications
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM medications
        WHERE patient_id = ?
        """,
        (patient_id,)
    )

    medications = cursor.fetchone()[0]

    print(
        f"Medications: {medications}"
    )

    # --------------------------------------------------------
    # Observations
    # --------------------------------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM observations
        WHERE patient_id = ?
        """,
        (patient_id,)
    )

    observations = cursor.fetchone()[0]

    print(
        f"Observations: {observations}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 65)
    print("CLINICAL AI DATA IMPORT")
    print("=" * 65)

    print()
    print(
        f"Excel file:\n{EXCEL_FILE}"
    )

    print()
    print(
        f"Database:\n{DB_FILE}"
    )

    # --------------------------------------------------------
    # Check Excel file
    # --------------------------------------------------------

    if not os.path.exists(EXCEL_FILE):

        print()
        print("ERROR: Excel file not found!")

        print(
            f"Expected location:\n{EXCEL_FILE}"
        )

        return

    # --------------------------------------------------------
    # Read Excel
    # --------------------------------------------------------

    print()
    print("Reading Excel file...")

    try:

        excel_file = pd.ExcelFile(
            EXCEL_FILE
        )

    except Exception as e:

        print(
            f"ERROR reading Excel: {e}"
        )

        return

    print()
    print(
        "Sheets found:"
    )

    print(
        excel_file.sheet_names
    )

    # --------------------------------------------------------
    # Open SQLite
    # --------------------------------------------------------

    connection = sqlite3.connect(
        DB_FILE
    )

    try:

        # ----------------------------------------------------
        # Import each table
        # ----------------------------------------------------

        for table_name, config in TABLE_CONFIG.items():

            if table_name not in excel_file.sheet_names:

                print()
                print(
                    f"WARNING: Sheet "
                    f"'{table_name}' not found."
                )

                continue

            print()
            print(
                f"Reading sheet: "
                f"{table_name}"
            )

            df = pd.read_excel(
                EXCEL_FILE,
                sheet_name=table_name
            )

            import_table(
                connection,
                df,
                table_name,
                config["patient_column"]
            )

        # ----------------------------------------------------
        # Create indexes
        # ----------------------------------------------------

        create_indexes(
            connection
        )

        # ----------------------------------------------------
        # Verify database
        # ----------------------------------------------------

        verify_database(
            connection
        )

        # ----------------------------------------------------
        # Verify patient IDs
        # ----------------------------------------------------

        verify_patient_ids(
            connection
        )

        # ----------------------------------------------------
        # Cross table check
        # ----------------------------------------------------

        cross_table_check(
            connection
        )

        # ----------------------------------------------------
        # Test patient
        # ----------------------------------------------------

        test_patient(
            connection
        )

        print()
        print("=" * 65)
        print("IMPORT COMPLETED SUCCESSFULLY")
        print("=" * 65)

    finally:

        connection.close()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    main()