import re


# ------------------------------------------------------
# EXTRACT VITALS
# ------------------------------------------------------

def extract_vitals(observations):

    if not observations:
        return {}

    text = str(observations).lower()

    vitals = {}

    # SpO2
    match = re.search(
        r"(?:spo2|oxygen\s*saturation|oxygen)\s*[:=]?\s*(\d+(?:\.\d+)?)",
        text
    )

    if match:
        vitals["spo2"] = float(match.group(1))

    # Heart rate
    match = re.search(
        r"(?:heart\s*rate|hr|pulse)\s*[:=]?\s*(\d+(?:\.\d+)?)",
        text
    )

    if match:
        vitals["heart_rate"] = float(match.group(1))

    # BP
    match = re.search(
        r"(?:bp|blood\s*pressure)\s*[:=]?\s*(\d+)\s*/\s*(\d+)",
        text
    )

    if match:
        vitals["systolic"] = float(match.group(1))
        vitals["diastolic"] = float(match.group(2))

    # Respiratory rate
    match = re.search(
        r"(?:respiratory\s*rate|rr)\s*[:=]?\s*(\d+(?:\.\d+)?)",
        text
    )

    if match:
        vitals["respiratory_rate"] = float(match.group(1))

    return vitals


# ------------------------------------------------------
# SAFETY ENGINE
# ------------------------------------------------------

def evaluate_safety(patient, trend_result):

    observations = patient.get("observations", "")
    symptoms = str(patient.get("symptoms", "")).lower()

    vitals = extract_vitals(observations)

    triggered_rules = []
    missing_required_data = []
    safety_findings = []
    rationale = []

    # --------------------------------------------------
    # REQUIRED DATA
    # --------------------------------------------------

    if "spo2" not in vitals:
        missing_required_data.append("SpO2")

    if "heart_rate" not in vitals:
        missing_required_data.append("Heart Rate")

    # --------------------------------------------------
    # CRITICAL SpO2
    # --------------------------------------------------

    if "spo2" in vitals:

        spo2 = vitals["spo2"]

        if spo2 < 90:

            triggered_rules.append(
                "CRITICAL_LOW_SPO2"
            )

            safety_findings.append(
                "Oxygen saturation is critically low."
            )

            rationale.append(
                f"SpO2 is {spo2}%, below the configured critical threshold."
            )

        elif spo2 < 94:

            triggered_rules.append(
                "LOW_SPO2"
            )

            safety_findings.append(
                "Oxygen saturation is below the configured safety threshold."
            )

            rationale.append(
                f"SpO2 is {spo2}%, indicating a concerning oxygen level."
            )

    # --------------------------------------------------
    # HEART RATE
    # --------------------------------------------------

    if "heart_rate" in vitals:

        hr = vitals["heart_rate"]

        if hr > 130:

            triggered_rules.append(
                "SEVERE_TACHYCARDIA"
            )

            safety_findings.append(
                "Heart rate is severely elevated."
            )

            rationale.append(
                f"Heart rate is {hr} bpm."
            )

        elif hr > 120:

            triggered_rules.append(
                "TACHYCARDIA"
            )

            safety_findings.append(
                "Heart rate is significantly elevated."
            )

            rationale.append(
                f"Heart rate is {hr} bpm."
            )

    # --------------------------------------------------
    # BLOOD PRESSURE
    # --------------------------------------------------

    if "systolic" in vitals:

        systolic = vitals["systolic"]

        if systolic >= 180:

            triggered_rules.append(
                "SEVERE_HYPERTENSION"
            )

            safety_findings.append(
                "Systolic blood pressure is severely elevated."
            )

            rationale.append(
                f"Systolic blood pressure is {systolic} mmHg."
            )

        elif systolic >= 160:

            triggered_rules.append(
                "HIGH_BLOOD_PRESSURE"
            )

            safety_findings.append(
                "Systolic blood pressure is significantly elevated."
            )

            rationale.append(
                f"Systolic blood pressure is {systolic} mmHg."
            )

    # --------------------------------------------------
    # RESPIRATORY SYMPTOMS
    # --------------------------------------------------

    respiratory_keywords = [
        "shortness of breath",
        "breathlessness",
        "difficulty breathing",
        "respiratory distress"
    ]

    respiratory_symptoms = any(
        keyword in symptoms
        for keyword in respiratory_keywords
    )

    if respiratory_symptoms:

        triggered_rules.append(
            "RESPIRATORY_SYMPTOMS"
        )

        safety_findings.append(
            "Respiratory symptoms are present."
        )

        rationale.append(
            "The reported symptoms include respiratory difficulty."
        )

    # --------------------------------------------------
    # TREND DETERIORATION
    # --------------------------------------------------

    if trend_result.get("deterioration_detected"):

        triggered_rules.append(
            "CLINICAL_DETERIORATION"
        )

        safety_findings.append(
            "Potential clinical deterioration detected."
        )

        rationale.append(
            "The Trend Engine detected concerning current measurements."
        )

    # --------------------------------------------------
    # FINAL STATUS
    # --------------------------------------------------

    if "CRITICAL_LOW_SPO2" in triggered_rules:

        status = "CRITICAL"

    elif (
        "SEVERE_TACHYCARDIA" in triggered_rules
        or "SEVERE_HYPERTENSION" in triggered_rules
    ):

        status = "CRITICAL"

    elif triggered_rules:

        status = "URGENT"

    elif missing_required_data:

        status = "INSUFFICIENT_DATA"

        safety_findings.append(
            "Current safety status cannot be completely assessed."
        )

        rationale.append(
            "Required physiological measurements are unavailable."
        )

    else:

        status = "NORMAL"

        safety_findings.append(
            "No configured urgent safety rule was triggered."
        )

        rationale.append(
            "Available measurements do not currently trigger the configured safety rules."
        )

    return {
        "status": status,
        "triggered_rules": triggered_rules,
        "missing_required_data": missing_required_data,
        "safety_findings": safety_findings,
        "rationale": rationale
    }