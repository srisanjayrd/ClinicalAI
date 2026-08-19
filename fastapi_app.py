from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import os
import pickle
import numpy as np

from database import (
    check_database,
    get_patient,
    get_patient_full_data,
    get_latest_observations,
    get_connection
)


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="Clinical AI Decision Support System",
    description="Clinical AI backend with database and ML risk prediction",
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
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "best_clinical_model.pkl"
)

IMPUTER_PATH = os.path.join(
    BASE_DIR,
    "clinical_imputer.pkl"
)

SCALER_PATH = os.path.join(
    BASE_DIR,
    "clinical_scaler.pkl"
)

ENCODER_PATH = os.path.join(
    BASE_DIR,
    "risk_label_encoder.pkl"
)

FEATURES_PATH = os.path.join(
    BASE_DIR,
    "model_features.pkl"
)


# ============================================================
# LOAD ML MODEL
# ============================================================

model = None
imputer = None
scaler = None
label_encoder = None
model_features = None


def load_ml_components():

    global model
    global imputer
    global scaler
    global label_encoder
    global model_features

    try:

        with open(MODEL_PATH, "rb") as f:
            model = pickle.load(f)

        with open(IMPUTER_PATH, "rb") as f:
            imputer = pickle.load(f)

        with open(SCALER_PATH, "rb") as f:
            scaler = pickle.load(f)

        with open(ENCODER_PATH, "rb") as f:
            label_encoder = pickle.load(f)

        with open(FEATURES_PATH, "rb") as f:
            model_features = pickle.load(f)

        print()
        print("=" * 70)
        print("ML MODEL LOADED")
        print("=" * 70)

        print("Model:", type(model).__name__)

        try:
            print("Features:", len(model_features))
        except Exception:
            print("Features: Unknown")

        print("=" * 70)
        print()

        return True

    except Exception as e:

        print()
        print("WARNING: ML MODEL COULD NOT BE LOADED")
        print(str(e))
        print()

        return False


load_ml_components()


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "application": "Clinical AI Decision Support System",
        "status": "running",
        "database": "SQLite",
        "api": "FastAPI",
        "docs": "/docs"
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    db = check_database()

    return {
        "status": "healthy",
        "database": db
    }


# ============================================================
# DATABASE STATUS
# ============================================================

@app.get("/database")
def database_status():

    return check_database()


# ============================================================
# GET ALL PATIENTS
# ============================================================

@app.get("/patients")
def get_patients():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT *
        FROM patients
        LIMIT 100
        """
    )

    rows = cursor.fetchall()

    conn.close()

    patients = [dict(row) for row in rows]

    return {
        "status": "success",
        "count": len(patients),
        "patients": patients
    }


# ============================================================
# GET PATIENT
# ============================================================

@app.get("/patient/{patient_id}")
def get_patient_api(patient_id: str):

    patient = get_patient(patient_id)

    if not patient:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    vitals = get_latest_observations(patient_id)

    return {
        "status": "success",
        "patient": patient,
        "vitals": vitals
    }


# ============================================================
# BUILD ML FEATURES
# ============================================================

def normalize_name(name):

    return (
        str(name)
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("/", "_")
    )


def build_feature_dictionary(patient, vitals):

    data = {}

    # --------------------------------------------------------
    # Patient fields
    # --------------------------------------------------------

    for key, value in patient.items():

        if key == "vitals":
            continue

        normalized = normalize_name(key)

        data[normalized] = value

    # --------------------------------------------------------
    # Vitals
    # --------------------------------------------------------

    for key, value in vitals.items():

        normalized = normalize_name(key)

        data[normalized] = value

    # --------------------------------------------------------
    # Common aliases
    # --------------------------------------------------------

    if "age" in data:
        data["patient_age"] = data["age"]

    if "heart_rate" in data:
        data["heartrate"] = data["heart_rate"]

    if "systolic_blood_pressure" in data:
        data["systolic_bp"] = data[
            "systolic_blood_pressure"
        ]

    if "diastolic_blood_pressure" in data:
        data["diastolic_bp"] = data[
            "diastolic_blood_pressure"
        ]

    if "oxygen_saturation" in data:
        data["spo2"] = data[
            "oxygen_saturation"
        ]

    if "respiratory_rate" in data:
        data["respiratoryrate"] = data[
            "respiratory_rate"
        ]

    return data


# ============================================================
# CONVERT VALUE TO NUMERIC
# ============================================================

def numeric_value(value):

    if value is None:
        return np.nan

    if isinstance(value, bool):
        return float(value)

    try:
        return float(value)
    except Exception:

        return np.nan


# ============================================================
# CREATE ML INPUT
# ============================================================

def create_ml_input(patient, vitals):

    if model_features is None:

        raise Exception(
            "model_features.pkl was not loaded"
        )

    data = build_feature_dictionary(
        patient,
        vitals
    )

    values = []

    for feature in model_features:

        feature_name = normalize_name(feature)

        value = data.get(
            feature_name,
            np.nan
        )

        values.append(
            numeric_value(value)
        )

    X = np.array(
        values,
        dtype=float
    ).reshape(1, -1)

    return X


# ============================================================
# ML RISK PREDICTION
# ============================================================

def predict_risk(patient, vitals):

    if model is None:

        raise Exception(
            "ML model is not loaded"
        )

    X = create_ml_input(
        patient,
        vitals
    )

    # --------------------------------------------------------
    # Imputation
    # --------------------------------------------------------

    if imputer is not None:

        X = imputer.transform(X)

    # --------------------------------------------------------
    # Scaling
    # --------------------------------------------------------

    if scaler is not None:

        X = scaler.transform(X)

    # --------------------------------------------------------
    # Prediction
    # --------------------------------------------------------

    prediction = model.predict(X)[0]

    probabilities = {}

    if hasattr(model, "predict_proba"):

        proba = model.predict_proba(X)[0]

        classes = model.classes_

        for cls, probability in zip(
            classes,
            proba
        ):

            try:

                if label_encoder is not None:

                    label = label_encoder.inverse_transform(
                        [int(cls)]
                    )[0]

                else:

                    label = str(cls)

            except Exception:

                label = str(cls)

            probabilities[str(label)] = round(
                float(probability) * 100,
                2
            )

    # --------------------------------------------------------
    # Predicted label
    # --------------------------------------------------------

    try:

        if label_encoder is not None:

            risk_label = label_encoder.inverse_transform(
                [int(prediction)]
            )[0]

        else:

            risk_label = str(prediction)

    except Exception:

        risk_label = str(prediction)

    risk_label = str(risk_label)

    # --------------------------------------------------------
    # Calculate risk score
    # --------------------------------------------------------

    normalized_probabilities = {
        str(k).lower(): float(v)
        for k, v in probabilities.items()
    }

    high_probability = 0

    medium_probability = 0

    low_probability = 0

    for label, probability in normalized_probabilities.items():

        if "high" in label:

            high_probability = probability

        elif "medium" in label or "moderate" in label:

            medium_probability = probability

        elif "low" in label:

            low_probability = probability

    # Weighted risk score
    risk_score = (
        low_probability * 0.20
        + medium_probability * 0.60
        + high_probability * 1.00
    )

    risk_score = round(
        min(100, max(0, risk_score)),
        2
    )

    # If probabilities aren't labelled, use prediction
    if (
        low_probability == 0
        and medium_probability == 0
        and high_probability == 0
    ):

        if "high" in risk_label.lower():

            risk_score = 85

        elif (
            "medium" in risk_label.lower()
            or "moderate" in risk_label.lower()
        ):

            risk_score = 55

        else:

            risk_score = 20

    return {
        "risk_level": risk_label,
        "risk_score": risk_score,
        "probabilities": probabilities,
        "model": type(model).__name__,
        "feature_count": len(model_features)
    }


# ============================================================
# PATIENT RISK ENDPOINT
# ============================================================

@app.get("/patient/{patient_id}/risk")
def patient_risk(patient_id: str):

    patient = get_patient(patient_id)

    if not patient:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    vitals = get_latest_observations(
        patient_id
    )

    try:

        risk = predict_risk(
            patient,
            vitals
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"ML prediction failed: {str(e)}"
        )

    return {
        "status": "success",
        "patient_id": patient_id,
        "patient": patient,
        "vitals": vitals,
        "risk": risk
    }


# ============================================================
# STARTUP MESSAGE
# ============================================================

@app.on_event("startup")
def startup_event():

    print()
    print("=" * 70)
    print("CLINICAL AI DECISION SUPPORT SYSTEM")
    print("=" * 70)

    print()
    print("Database:")

    db = check_database()

    print(db["path"])

    print()
    print(
        "Database status:",
        db["status"].upper()
    )

    for table, count in db["tables"].items():

        print(
            f"{table:<20}: {count:,} rows"
        )

    print()

    if model is not None:

        print(
            "ML Model status: LOADED"
        )

    else:

        print(
            "ML Model status: NOT LOADED"
        )

    print()
    print("=" * 70)