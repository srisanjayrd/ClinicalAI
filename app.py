from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid

import database


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="Clinical AI Decision Support System",
    description="Clinical AI backend API",
    version="1.0.0"
)


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
def startup():

    database.initialize_database()

    print()
    print("=" * 70)
    print("CLINICAL AI DECISION SUPPORT SYSTEM")
    print("=" * 70)

    print()
    print("Database:")
    print(database.DATABASE_PATH)

    health = database.database_health()

    print()
    print("Database status:", health["status"])
    print("Application patients:", health["app_patients"])

    print()
    print("=" * 70)
    print("Application startup complete.")
    print("=" * 70)


# ============================================================
# PATIENT INPUT MODEL
# ============================================================

class PatientCreate(BaseModel):

    name: str

    age: Optional[int] = None

    gender: Optional[str] = None

    phone: Optional[str] = None

    email: Optional[str] = None

    symptoms: Optional[str] = None

    medical_history: Optional[str] = None

    medications: Optional[str] = None


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "system": "Clinical AI Decision Support System",
        "status": "running",
        "database": "SQLite",
        "database_file": database.DATABASE_PATH
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    return database.database_health()


# ============================================================
# CREATE PATIENT
# ============================================================

@app.post("/patients")
def create_patient(patient: PatientCreate):

    # Generate unique patient ID
    patient_id = str(uuid.uuid4())

    try:

        result = database.create_patient(
            patient_id=patient_id,
            name=patient.name,
            age=patient.age,
            gender=patient.gender,
            phone=patient.phone,
            email=patient.email,
            symptoms=patient.symptoms,
            medical_history=patient.medical_history,
            medications=patient.medications
        )

        return {
            "status": "success",
            "message": "Patient created successfully",
            "patient": result
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ============================================================
# GET ALL PATIENTS
# ============================================================

@app.get("/patients")
def get_patients():

    try:

        patients = database.get_all_patients()

        return {
            "status": "success",
            "count": len(patients),
            "patients": patients
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ============================================================
# GET ONE PATIENT
# ============================================================

@app.get("/patient/{patient_id}")
def get_patient(patient_id: str):

    patient = database.get_patient(patient_id)

    if patient is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    return {
        "status": "success",
        "patient": patient
    }


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )