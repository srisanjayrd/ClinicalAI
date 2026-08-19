import sqlite3
import os
from uuid import uuid4
from datetime import datetime

# ============================================================
# DATABASE LOCATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "clinical_ai.db")


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def init_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            patient_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            symptoms TEXT,
            medical_history TEXT,
            medications TEXT,
            observations TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()

    print("Database initialized successfully.")
    print("Database:", DATABASE_PATH)


# ============================================================
# CREATE PATIENT
# ============================================================

def create_patient(
    name,
    age=None,
    gender=None,
    symptoms=None,
    medical_history=None,
    medications=None,
    observations=None
):

    patient_id = str(uuid4())

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO patients (
            patient_id,
            name,
            age,
            gender,
            symptoms,
            medical_history,
            medications,
            observations,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        patient_id,
        name,
        age,
        gender,
        symptoms,
        medical_history,
        medications,
        observations,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()

    return patient_id


# ============================================================
# GET PATIENT
# ============================================================

def get_patient(patient_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,))

    patient = cursor.fetchone()

    conn.close()

    if patient is None:
        return None

    return dict(patient)


# ============================================================
# GET ALL PATIENTS
# ============================================================

def get_all_patients():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM patients
        ORDER BY created_at DESC
    """)

    patients = cursor.fetchall()

    conn.close()

    return [dict(patient) for patient in patients]


# ============================================================
# INITIALIZE DATABASE WHEN FILE IS RUN/IMPORTED
# ============================================================

init_database()
import sqlite3
import os
from datetime import datetime


DATABASE_PATH = os.path.join(
    os.path.dirname(__file__),
    "clinical_ai.db"
)


def save_document(
    patient_id: str,
    filename: str,
    content_type: str,
    file_data: bytes
):

   def get_patient_documents(patient_id: str):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            patient_id,
            filename,
            content_type,
            uploaded_at
        FROM patient_documents
        WHERE patient_id = ?
        ORDER BY uploaded_at DESC
    """, (patient_id,))

    documents = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return documents

    """
    Store an uploaded document in SQLite.
    """

    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    # Make sure documents table exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patient_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            content_type TEXT,
            file_data BLOB NOT NULL,
            uploaded_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        INSERT INTO patient_documents
        (
            patient_id,
            filename,
            content_type,
            file_data,
            uploaded_at
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        patient_id,
        filename,
        content_type,
        file_data,
        datetime.now().isoformat()
    ))

    document_id = cursor.lastrowid

    conn.commit()
    conn.close()
    

    return document_id
def get_document(document_id: int):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            patient_id,
            filename,
            content_type,
            file_data,
            uploaded_at
        FROM patient_documents
        WHERE id = ?
    """, (document_id,))

    document = cursor.fetchone()

    conn.close()

    if document is None:
        return None

    return dict(document)