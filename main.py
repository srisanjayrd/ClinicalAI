from fastapi import FastAPI, HTTPException
from datetime import datetime

from database import (
    get_all_patients,
    get_patient,
    get_conditions,
    get_encounters,
    get_medications,
    get_observations,
    get_complete_patient,
    database_health,
    patient_exists
)

from trend_engine import calculate_trend

from safety_engine import safety_analysis

from models import (
    TrendRequest,
    SafetyRequest,
    FeedbackRequest
)


# =========================================================
# FASTAPI
# =========================================================

app = FastAPI(

    title="ClinicalAI P2 Backend",

    description="""
    Clinical AI Decision Support Backend.

    Provides:

    - Patient retrieval
    - Patient history
    - Conditions
    - Encounters
    - Medications
    - Observations
    - Trend analysis
    - Safety analysis
    """,

    version="1.0.0"
)


# =========================================================
# ROOT
# =========================================================

@app.get("/")
def root():

    return {

        "status": "success",

        "message":
            "ClinicalAI P2 Backend is running",

        "service":
            "FastAPI",

        "version":
            "1.0.0"
    }


# =========================================================
# HEALTH
# =========================================================

@app.get("/health")
def health():

    return {

        "status": "healthy",

        "service":
            "ClinicalAI P2 Backend"
    }


# =========================================================
# DATABASE HEALTH
# =========================================================

@app.get("/database/health")
def db_health():

    return {

        "status": "success",

        "database":
            database_health()
    }


# =========================================================
# ALL PATIENTS
# =========================================================

@app.get("/patients")
def patients():

    data = get_all_patients()

    result = []

    for patient in data:

        result.append({

            "patient_id":
                patient.get("Id"),

            "first_name":
                patient.get("FIRST"),

            "last_name":
                patient.get("LAST"),

            "birthdate":
                patient.get("BIRTHDATE"),

            "gender":
                patient.get("GENDER"),

            "city":
                patient.get("CITY"),

            "state":
                patient.get("STATE")
        })


    return {

        "status":
            "success",

        "count":
            len(result),

        "patients":
            result
    }


# =========================================================
# SINGLE PATIENT
# =========================================================

@app.get("/patient/{patient_id}")
def patient(patient_id: str):

    data = get_patient(
        patient_id
    )

    if data is None:

        raise HTTPException(

            status_code=404,

            detail="Patient not found"
        )


    return {

        "status":
            "success",

        "patient":
            data
    }


# =========================================================
# PATIENT CONDITIONS
# =========================================================

@app.get(
    "/patient/{patient_id}/conditions"
)
def patient_conditions(
    patient_id: str
):

    if not patient_exists(
        patient_id
    ):

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )


    data = get_conditions(
        patient_id
    )


    return {

        "status":
            "success",

        "patient_id":
            patient_id,

        "count":
            len(data),

        "conditions":
            data
    }


# =========================================================
# PATIENT ENCOUNTERS
# =========================================================

@app.get(
    "/patient/{patient_id}/encounters"
)
def patient_encounters(
    patient_id: str
):

    if not patient_exists(
        patient_id
    ):

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )


    data = get_encounters(
        patient_id
    )


    return {

        "status":
            "success",

        "patient_id":
            patient_id,

        "count":
            len(data),

        "encounters":
            data
    }


# =========================================================
# PATIENT MEDICATIONS
# =========================================================

@app.get(
    "/patient/{patient_id}/medications"
)
def patient_medications(
    patient_id: str
):

    if not patient_exists(
        patient_id
    ):

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )


    data = get_medications(
        patient_id
    )


    return {

        "status":
            "success",

        "patient_id":
            patient_id,

        "count":
            len(data),

        "medications":
            data
    }


# =========================================================
# PATIENT OBSERVATIONS
# =========================================================

@app.get(
    "/patient/{patient_id}/observations"
)
def patient_observations(
    patient_id: str
):

    if not patient_exists(
        patient_id
    ):

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )


    data = get_observations(
        patient_id
    )


    return {

        "status":
            "success",

        "patient_id":
            patient_id,

        "count":
            len(data),

        "observations":
            data
    }


# =========================================================
# COMPLETE PATIENT
# =========================================================

@app.get(
    "/patient/{patient_id}/complete"
)
def complete_patient(
    patient_id: str
):

    data = get_complete_patient(
        patient_id
    )


    if data is None:

        raise HTTPException(

            status_code=404,

            detail="Patient not found"
        )


    return {

        "status":
            "success",

        "data":
            data
    }


# =========================================================
# TREND
# =========================================================

@app.post("/trend")
def trend(request: TrendRequest):

    if not patient_exists(
        request.patient_id
    ):

        raise HTTPException(

            status_code=404,

            detail="Patient not found"
        )


    values = request.values


    # -----------------------------------------------------
    # IF VALUES NOT PROVIDED, TRY TO GET FROM OBSERVATIONS
    # -----------------------------------------------------

    if not values:

        observations = get_observations(
            request.patient_id,
            limit=1000
        )

        values = []


        for observation in observations:

            description = str(
                observation.get(
                    "DESCRIPTION",
                    ""
                )
            ).lower()


            if request.vital.lower() in description:

                raw_value = observation.get(
                    "VALUE"
                )

                try:

                    value = float(
                        raw_value
                    )

                    values.append(
                        value
                    )

                except:

                    pass


        values.reverse()


    result = calculate_trend(
        values
    )


    return {

        "status":
            "success",

        "patient_id":
            request.patient_id,

        "vital":
            request.vital,

        "result":
            result
    }


# =========================================================
# SAFETY
# =========================================================

@app.post("/safety")
def safety(
    request: SafetyRequest
):

    if not patient_exists(
        request.patient_id
    ):

        raise HTTPException(

            status_code=404,

            detail="Patient not found"
        )


    result = safety_analysis(

        heart_rate=
            request.heart_rate,

        systolic_bp=
            request.systolic_bp,

        diastolic_bp=
            request.diastolic_bp,

        respiratory_rate=
            request.respiratory_rate,

        oxygen_saturation=
            request.oxygen_saturation,

        temperature=
            request.temperature
    )


    return {

        "status":
            "success",

        "patient_id":
            request.patient_id,

        "safety":
            result
    }


# =========================================================
# ASSESS PATIENT
# =========================================================

@app.get(
    "/assess/{patient_id}"
)
def assess_patient(
    patient_id: str
):

    data = get_complete_patient(
        patient_id
    )


    if data is None:

        raise HTTPException(

            status_code=404,

            detail="Patient not found"
        )


    patient = data["patient"]


    observations = data["observations"]


    # -----------------------------------------------------
    # LATEST VITALS
    # -----------------------------------------------------

    vitals = {

        "heart_rate":
            None,

        "systolic_bp":
            None,

        "diastolic_bp":
            None,

        "respiratory_rate":
            None,

        "oxygen_saturation":
            None,

        "temperature":
            None
    }


    # -----------------------------------------------------
    # EXTRACT OBSERVATIONS
    # -----------------------------------------------------

    for observation in observations:

        description = str(
            observation.get(
                "DESCRIPTION",
                ""
            )
        ).lower()


        raw_value = observation.get(
            "VALUE"
        )


        try:

            value = float(
                raw_value
            )

        except:

            continue


        if (
            vitals["heart_rate"] is None
            and (
                "heart rate" in description
                or "heart rate" == description
            )
        ):

            vitals["heart_rate"] = value


        elif (
            vitals["systolic_bp"] is None
            and "systolic blood pressure"
            in description
        ):

            vitals["systolic_bp"] = value


        elif (
            vitals["diastolic_bp"] is None
            and "diastolic blood pressure"
            in description
        ):

            vitals["diastolic_bp"] = value


        elif (
            vitals["respiratory_rate"] is None
            and "respiratory rate"
            in description
        ):

            vitals["respiratory_rate"] = value


        elif (
            vitals["oxygen_saturation"] is None
            and "oxygen saturation"
            in description
        ):

            vitals["oxygen_saturation"] = value


        elif (
            vitals["temperature"] is None
            and "temperature"
            in description
        ):

            vitals["temperature"] = value


    # -----------------------------------------------------
    # SAFETY
    # -----------------------------------------------------

    safety_result = safety_analysis(

        heart_rate=
            vitals["heart_rate"],

        systolic_bp=
            vitals["systolic_bp"],

        diastolic_bp=
            vitals["diastolic_bp"],

        respiratory_rate=
            vitals["respiratory_rate"],

        oxygen_saturation=
            vitals["oxygen_saturation"],

        temperature=
            vitals["temperature"]
    )


    # -----------------------------------------------------
    # RESPONSE
    # -----------------------------------------------------

    return {

        "status":
            "success",

        "patient_id":
            patient_id,

        "patient":
            patient,

        "vitals":
            vitals,

        "safety":
            safety_result,

        "counts": {

            "conditions":
                len(
                    data["conditions"]
                ),

            "encounters":
                len(
                    data["encounters"]
                ),

            "medications":
                len(
                    data["medications"]
                ),

            "observations":
                len(
                    data["observations"]
                )
        }
    }


# =========================================================
# FEEDBACK
# =========================================================

@app.post("/feedback")
def feedback(
    request: FeedbackRequest
):

    return {

        "status":
            "success",

        "message":
            "Feedback received",

        "patient_id":
            request.patient_id,

        "timestamp":
            datetime.now().isoformat(),

        "feedback":
            request.feedback,

        "clinician_decision":
            request.clinician_decision,

        "accepted":
            request.accepted
    }