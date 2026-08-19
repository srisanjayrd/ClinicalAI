import re
from typing import Optional


# ------------------------------------------------------
# EXTRACT VITALS
# ------------------------------------------------------

def extract_vitals(observations):

    if not observations:
        return {}

    text = str(observations).lower()

    vitals = {}

    # Heart rate
    match = re.search(
        r"(?:heart\s*rate|hr|pulse)\s*[:=]?\s*(\d+(?:\.\d+)?)",
        text
    )

    if match:
        vitals["heart_rate"] = float(match.group(1))

    # SpO2
    match = re.search(
        r"(?:spo2|oxygen\s*saturation|oxygen)\s*[:=]?\s*(\d+(?:\.\d+)?)",
        text
    )

    if match:
        vitals["spo2"] = float(match.group(1))

    # Blood pressure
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

    # Temperature
    match = re.search(
        r"(?:temperature|temp)\s*[:=]?\s*(\d+(?:\.\d+)?)",
        text
    )

    if match:
        vitals["temperature"] = float(match.group(1))

    return vitals


# ------------------------------------------------------
# ANALYZE TREND
# ------------------------------------------------------

def analyze_trend(patient):

    observations = patient.get("observations")

    vitals = extract_vitals(observations)

    trends = []
    missing = []

    # ----------------------------------------------
    # CURRENT VITALS
    # ----------------------------------------------

    if "spo2" in vitals:

        spo2 = vitals["spo2"]

        if spo2 < 90:
            direction = "decreasing"
            deterioration = True

        elif spo2 < 94:
            direction = "concerning"
            deterioration = True

        else:
            direction = "stable"
            deterioration = False

        trends.append({
            "metric": "SpO2",
            "direction": direction,
            "absolute_change": None,
            "percentage_change": None,
            "baseline_deviation": None,
            "monotonic_deterioration": deterioration
        })

    else:
        missing.append("SpO2")

    # ----------------------------------------------
    # HEART RATE
    # ----------------------------------------------

    if "heart_rate" in vitals:

        hr = vitals["heart_rate"]

        if hr > 120:
            direction = "increasing"
            deterioration = True

        elif hr > 100:
            direction = "elevated"
            deterioration = True

        else:
            direction = "stable"
            deterioration = False

        trends.append({
            "metric": "Heart Rate",
            "direction": direction,
            "absolute_change": None,
            "percentage_change": None,
            "baseline_deviation": None,
            "monotonic_deterioration": deterioration
        })

    else:
        missing.append("Heart Rate")

    # ----------------------------------------------
    # BLOOD PRESSURE
    # ----------------------------------------------

    if "systolic" in vitals:

        systolic = vitals["systolic"]

        if systolic >= 180:
            direction = "severely elevated"
            deterioration = True

        elif systolic >= 140:
            direction = "elevated"
            deterioration = True

        else:
            direction = "stable"
            deterioration = False

        trends.append({
            "metric": "Systolic Blood Pressure",
            "direction": direction,
            "absolute_change": None,
            "percentage_change": None,
            "baseline_deviation": None,
            "monotonic_deterioration": deterioration
        })

    else:
        missing.append("Blood Pressure")

    # ----------------------------------------------
    # DETERMINE OVERALL TREND
    # ----------------------------------------------

    deterioration_detected = any(
        item["monotonic_deterioration"]
        for item in trends
    )

    if not trends:
        status = "INSUFFICIENT_DATA"

    else:
        status = "ANALYZED"

    return {
        "status": status,
        "trends": trends,
        "deterioration_detected": deterioration_detected,
        "missing_observations": missing
    }