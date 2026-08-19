from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

import database


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="Clinical AI Decision Support System",
    description="Clinical AI backend and database API",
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
# STARTUP
# ============================================================

@app.on_event("startup")
def startup_event():

    print()
    print("=" * 70)
    print("CLINICAL AI DECISION SUPPORT SYSTEM")
    print("=" * 70)

    print()

    print("Database:")
    print(database.DB_PATH)

    print()

    health = database.check_database()

    if health["status"] == "connected":

        print("Database status: CONNECTED")

        for table, count in health["tables"].items():

            print(
                f"{table:<20}: {count:,} rows"
            )

    else:

        print("Database status: ERROR")
        print(health)

    print()
    print("=" * 70)
    print("Application startup complete.")
    print("=" * 70)
    print()


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "system": "Clinical AI Decision Support System",
        "status": "running",
        "database": database.DB_PATH.name,
        "docs": "/docs"
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    result = database.check_database()

    if result["status"] == "connected":

        return {
            "status": "healthy",
            "database": "connected",
            "tables": result["tables"]
        }

    return {
        "status": "unhealthy",
        "database": "disconnected",
        "details": result
    }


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
# GET SINGLE PATIENT
# ============================================================

@app.get("/patient/{patient_id}")
def get_patient(patient_id: str):

    try:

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

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ============================================================
# ASSESSMENT MODEL
# ============================================================

def calculate_risk(vitals):

    """
    Temporary clinical risk scoring function.

    This is used to make sure the complete
    FastAPI -> Flask -> Dashboard pipeline works.

    Replace this function later with your trained
    ML model prediction.
    """

    score = 0

    heart_rate = vitals.get("heart_rate")
    systolic = vitals.get("systolic_blood_pressure")
    diastolic = vitals.get("diastolic_blood_pressure")
    respiratory = vitals.get("respiratory_rate")
    temperature = vitals.get("temperature")
    oxygen = vitals.get("oxygen_saturation")

    # Heart rate
    if heart_rate is not None:

        if heart_rate > 120 or heart_rate < 50:
            score += 20

        elif heart_rate > 100:
            score += 10

    # Blood pressure
    if systolic is not None:

        if systolic >= 180 or systolic < 90:
            score += 20

        elif systolic >= 140:
            score += 10

    if diastolic is not None:

        if diastolic >= 120 or diastolic < 60:
            score += 15

    # Respiratory rate
    if respiratory is not None:

        if respiratory > 24 or respiratory < 10:
            score += 20

        elif respiratory > 20:
            score += 10

    # Temperature
    if temperature is not None:

        if temperature >= 39 or temperature < 35:
            score += 20

        elif temperature >= 38:
            score += 10

    # Oxygen
    if oxygen is not None:

        if oxygen < 90:
            score += 30

        elif oxygen < 94:
            score += 20

    score = min(score, 100)

    if score >= 70:
        level = "High"

    elif score >= 35:
        level = "Medium"

    else:
        level = "Low"

    return score, level


# ============================================================
# ASSESS PATIENT
# ============================================================

@app.get("/assess/{patient_id}")
def assess_patient(patient_id: str):

    patient = database.get_patient(patient_id)

    if patient is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # --------------------------------------------------------
    # Try to get vitals from patient record
    # --------------------------------------------------------

    vitals = {
        "heart_rate": patient.get("heart_rate"),
        "systolic_blood_pressure":
            patient.get("systolic_blood_pressure"),
        "diastolic_blood_pressure":
            patient.get("diastolic_blood_pressure"),
        "respiratory_rate":
            patient.get("respiratory_rate"),
        "temperature":
            patient.get("temperature"),
        "oxygen_saturation":
            patient.get("oxygen_saturation")
    }

    # --------------------------------------------------------
    # If your patient table stores vitals differently,
    # these can remain None and the dashboard will still work.
    # --------------------------------------------------------

    score, level = calculate_risk(vitals)

    # Number of available vitals
    available_vitals = sum(
        1 for value in vitals.values()
        if value is not None
    )

    # Risk signal count
    risk_signals = 0

    if score >= 35:
        risk_signals += 1

    if score >= 70:
        risk_signals += 1

    return {

        "status": "success",

        "patient": {

            "patient_id":
                patient.get("patient_id"),

            "name":
                patient.get("name"),

            "age":
                patient.get("age"),

            "gender":
                patient.get("gender")
        },

        "risk": {

            "score": score,

            "level": level,

            "risk_signals":
                risk_signals
        },

        "clinical_trend_score": score,

        "model": {

            "name":
                "Clinical Risk Model",

            "type":
                "Risk Scoring Model",

            "features":
                available_vitals
        },

        "vitals": vitals,

        "probability": {

            "low":
                round(
                    max(0, 100 - score * 1.2),
                    2
                ),

            "medium":
                round(
                    min(100, score * 0.8),
                    2
                ),

            "high":
                round(
                    min(100, score * 0.5),
                    2
                )
        }
    }


# ============================================================
# RUN DIRECTLY
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )