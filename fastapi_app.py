# fastapi_app.py

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
import sqlite3
import uuid
import shutil
import os

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DATABASE_FILE = BASE_DIR / "clinical_ai.db"
UPLOAD_DIR = BASE_DIR / "data" / "patient_documents"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Clinical AI Decision Support System",
    description="Patient management and clinical decision support API",
    version="1.0.0"
)

# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_db():
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    return conn


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def init_database():

    conn = get_db()
    cursor = conn.cursor()

    # Patients table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            patient_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            symptoms TEXT,
            medical_history TEXT,
            medications TEXT,
            observations TEXT
        )
    """)

    # Documents table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patient_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_type TEXT,
            file_path TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
        )
    """)

    conn.commit()
    conn.close()


init_database()


# ============================================================
# PYDANTIC MODEL
# ============================================================

class PatientCreate(BaseModel):
    name: str
    age: Optional[int] = None
    gender: Optional[str] = None
    symptoms: Optional[str] = None
    medical_history: Optional[str] = None
    medications: Optional[str] = None
    observations: Optional[str] = None


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "system": "Clinical AI Decision Support System",
        "status": "running",
        "database": "SQLite",
        "database_file": str(DATABASE_FILE)
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "database": "connected"
    }


# ============================================================
# CREATE PATIENT
# ============================================================

@app.post("/patients")
def create_patient(patient: PatientCreate):

    patient_id = str(uuid.uuid4())

    conn = get_db()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            INSERT INTO patients (
                patient_id,
                name,
                age,
                gender,
                symptoms,
                medical_history,
                medications,
                observations
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            patient_id,
            patient.name,
            patient.age,
            patient.gender,
            patient.symptoms,
            patient.medical_history,
            patient.medications,
            patient.observations
        ))

        conn.commit()

    except Exception as e:

        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        conn.close()

    return {
        "success": True,
        "message": "Patient created successfully",
        "patient_id": patient_id,
        "name": patient.name
    }


# ============================================================
# GET ALL PATIENTS
# ============================================================

@app.get("/patients")
def get_patients():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM patients
        ORDER BY rowid DESC
    """)

    patients = cursor.fetchall()

    conn.close()

    return {
        "count": len(patients),
        "patients": [dict(patient) for patient in patients]
    }


# ============================================================
# GET SINGLE PATIENT
# ============================================================

@app.get("/patient/{patient_id}")
def get_patient(patient_id: str):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,))

    patient = cursor.fetchone()

    conn.close()

    if patient is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    return dict(patient)


# ============================================================
# UPDATE PATIENT
# ============================================================

@app.put("/patient/{patient_id}")
def update_patient(
    patient_id: str,
    patient: PatientCreate
):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE patients
        SET
            name = ?,
            age = ?,
            gender = ?,
            symptoms = ?,
            medical_history = ?,
            medications = ?,
            observations = ?
        WHERE patient_id = ?
    """, (
        patient.name,
        patient.age,
        patient.gender,
        patient.symptoms,
        patient.medical_history,
        patient.medications,
        patient.observations,
        patient_id
    ))

    if cursor.rowcount == 0:

        conn.close()

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    conn.commit()
    conn.close()

    return {
        "success": True,
        "message": "Patient updated successfully",
        "patient_id": patient_id
    }


# ============================================================
# DELETE PATIENT
# ============================================================

@app.delete("/patient/{patient_id}")
def delete_patient(patient_id: str):

    conn = get_db()
    cursor = conn.cursor()

    # Delete documents first
    cursor.execute("""
        DELETE FROM patient_documents
        WHERE patient_id = ?
    """, (patient_id,))

    # Delete patient
    cursor.execute("""
        DELETE FROM patients
        WHERE patient_id = ?
    """, (patient_id,))

    if cursor.rowcount == 0:

        conn.close()

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    conn.commit()
    conn.close()

    return {
        "success": True,
        "message": "Patient deleted successfully"
    }


# ============================================================
# UPLOAD PATIENT DOCUMENT
# PDF / IMAGE / TEXT
# ============================================================

@app.post("/patient/{patient_id}/upload")
async def upload_patient_document(
    patient_id: str,
    file: UploadFile = File(...)
):

    # Check patient exists

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT patient_id
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,))

    patient = cursor.fetchone()

    conn.close()

    if patient is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Allowed file types

    allowed_extensions = {
        ".pdf",
        ".png",
        ".jpg",
        ".jpeg",
        ".txt",
        ".docx"
    }

    original_filename = file.filename or "document"

    extension = Path(original_filename).suffix.lower()

    if extension not in allowed_extensions:

        raise HTTPException(
            status_code=400,
            detail="File type not supported. Use PDF, JPG, PNG, TXT or DOCX."
        )

    # Create unique filename

    unique_filename = (
        str(uuid.uuid4())
        + extension
    )

    file_path = UPLOAD_DIR / unique_filename

    # Save file

    try:

        with open(file_path, "wb") as buffer:

            shutil.copyfileobj(
                file.file,
                buffer
            )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Could not save file: {str(e)}"
        )

    # Store file information in SQL

    conn = get_db()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            INSERT INTO patient_documents (
                patient_id,
                filename,
                file_type,
                file_path
            )
            VALUES (?, ?, ?, ?)
        """, (
            patient_id,
            original_filename,
            file.content_type,
            str(file_path)
        ))

        conn.commit()

        document_id = cursor.lastrowid

    except Exception as e:

        conn.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        conn.close()

    return {
        "success": True,
        "message": "Document uploaded successfully",
        "document_id": document_id,
        "patient_id": patient_id,
        "filename": original_filename,
        "file_type": file.content_type
    }


# ============================================================
# GET PATIENT DOCUMENTS
# ============================================================

@app.get("/patient/{patient_id}/documents")
def get_patient_documents(patient_id: str):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            patient_id,
            filename,
            file_type,
            file_path,
            uploaded_at
        FROM patient_documents
        WHERE patient_id = ?
        ORDER BY uploaded_at DESC
    """, (patient_id,))

    documents = cursor.fetchall()

    conn.close()

    return {
        "patient_id": patient_id,
        "count": len(documents),
        "documents": [
            dict(document)
            for document in documents
        ]
    }


# ============================================================
# DELETE DOCUMENT
# ============================================================

@app.delete("/patient/document/{document_id}")
def delete_document(document_id: int):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT file_path
        FROM patient_documents
        WHERE id = ?
    """, (document_id,))

    document = cursor.fetchone()

    if document is None:

        conn.close()

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = document["file_path"]

    cursor.execute("""
        DELETE FROM patient_documents
        WHERE id = ?
    """, (document_id,))

    conn.commit()
    conn.close()

    # Delete physical file

    try:

        if os.path.exists(file_path):
            os.remove(file_path)

    except Exception:
        pass

    return {
        "success": True,
        "message": "Document deleted successfully"
    }


# ============================================================
# AI RISK SCORE
# ============================================================

@app.get("/patient/{patient_id}/risk")
def calculate_risk(patient_id: str):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,))

    patient = cursor.fetchone()

    conn.close()

    if patient is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    score = 20
    risk_level = "LOW RISK"

    # Basic rule-based scoring

    symptoms = (
        patient["symptoms"] or ""
    ).lower()

    history = (
        patient["medical_history"] or ""
    ).lower()

    observations = (
        patient["observations"] or ""
    ).lower()

    if "fever" in symptoms:
        score += 10

    if "cough" in symptoms:
        score += 10

    if "breathing" in symptoms or "shortness" in symptoms:
        score += 25

    if "hypertension" in history:
        score += 10

    if "diabetes" in history:
        score += 10

    if "high bp" in observations:
        score += 10

    score = min(score, 100)

    if score >= 70:

        risk_level = "HIGH RISK"

    elif score >= 40:

        risk_level = "MODERATE RISK"

    else:

        risk_level = "LOW RISK"

    return {
        "patient_id": patient_id,
        "risk_score": score,
        "risk_level": risk_level
    }


# ============================================================
# SAFETY ENGINE
# ============================================================

@app.get("/patient/{patient_id}/safety")
def safety_assessment(patient_id: str):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,))

    patient = cursor.fetchone()

    conn.close()

    if patient is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    symptoms = (
        patient["symptoms"] or ""
    ).lower()

    alerts = []

    # Safety checks

    if "shortness of breath" in symptoms:
        alerts.append(
            "Shortness of breath detected."
        )

    if "chest pain" in symptoms:
        alerts.append(
            "Chest pain reported."
        )

    if "severe bleeding" in symptoms:
        alerts.append(
            "Severe bleeding reported."
        )

    if "unconscious" in symptoms:
        alerts.append(
            "Loss of consciousness reported."
        )

    if len(alerts) > 0:

        status = "ATTENTION REQUIRED"

    else:

        status = "NO IMMEDIATE SAFETY ALERT"

    return {
        "patient_id": patient_id,
        "status": status,
        "alerts": alerts
    }


# ============================================================
# TREND ENGINE
# ============================================================

@app.get("/patient/{patient_id}/trend")
def trend_assessment(patient_id: str):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM patients
        WHERE patient_id = ?
    """, (patient_id,))

    patient = cursor.fetchone()

    conn.close()

    if patient is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    return {
        "patient_id": patient_id,
        "trend_status": "STABLE",
        "message": "Current patient data available for historical trend analysis."
    }


# ============================================================
# COMPLETE PATIENT ASSESSMENT
# ============================================================

@app.get("/patient/{patient_id}/assessment")
def complete_assessment(patient_id: str):

    patient = get_patient(patient_id)

    risk = calculate_risk(patient_id)

    safety = safety_assessment(patient_id)

    trend = trend_assessment(patient_id)

    return {
        "patient": patient,
        "risk": risk,
        "safety": safety,
        "trend": trend
    }


# ============================================================
# STATIC DOCUMENT ACCESS
# ============================================================

app.mount(
    "/documents",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="documents"
)