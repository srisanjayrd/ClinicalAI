# =========================================================
# SAFETY ENGINE
# =========================================================

def safety_analysis(

    heart_rate=None,

    systolic_bp=None,

    diastolic_bp=None,

    respiratory_rate=None,

    oxygen_saturation=None,

    temperature=None

):

    signals = []

    score = 0

    missing = []


    # =====================================================
    # HEART RATE
    # =====================================================

    if heart_rate is None:

        missing.append(
            "heart_rate"
        )

    else:

        if heart_rate < 50:

            signals.append({
                "vital": "heart_rate",
                "value": heart_rate,
                "severity": "moderate",
                "message": "Low heart rate"
            })

            score += 20


        elif heart_rate > 120:

            signals.append({
                "vital": "heart_rate",
                "value": heart_rate,
                "severity": "moderate",
                "message": "High heart rate"
            })

            score += 20


    # =====================================================
    # SYSTOLIC BP
    # =====================================================

    if systolic_bp is None:

        missing.append(
            "systolic_bp"
        )

    else:

        if systolic_bp < 90:

            signals.append({
                "vital": "systolic_bp",
                "value": systolic_bp,
                "severity": "high",
                "message": "Low systolic blood pressure"
            })

            score += 30


        elif systolic_bp >= 180:

            signals.append({
                "vital": "systolic_bp",
                "value": systolic_bp,
                "severity": "high",
                "message": "Very high systolic blood pressure"
            })

            score += 30


    # =====================================================
    # DIASTOLIC BP
    # =====================================================

    if diastolic_bp is None:

        missing.append(
            "diastolic_bp"
        )

    else:

        if diastolic_bp >= 120:

            signals.append({
                "vital": "diastolic_bp",
                "value": diastolic_bp,
                "severity": "high",
                "message": "Very high diastolic blood pressure"
            })

            score += 30


    # =====================================================
    # RESPIRATORY RATE
    # =====================================================

    if respiratory_rate is None:

        missing.append(
            "respiratory_rate"
        )

    else:

        if respiratory_rate < 8:

            signals.append({
                "vital": "respiratory_rate",
                "value": respiratory_rate,
                "severity": "high",
                "message": "Low respiratory rate"
            })

            score += 30


        elif respiratory_rate > 30:

            signals.append({
                "vital": "respiratory_rate",
                "value": respiratory_rate,
                "severity": "high",
                "message": "High respiratory rate"
            })

            score += 30


    # =====================================================
    # OXYGEN SATURATION
    # =====================================================

    if oxygen_saturation is None:

        missing.append(
            "oxygen_saturation"
        )

    else:

        if oxygen_saturation < 90:

            signals.append({
                "vital": "oxygen_saturation",
                "value": oxygen_saturation,
                "severity": "high",
                "message": "Very low oxygen saturation"
            })

            score += 40


        elif oxygen_saturation < 94:

            signals.append({
                "vital": "oxygen_saturation",
                "value": oxygen_saturation,
                "severity": "moderate",
                "message": "Reduced oxygen saturation"
            })

            score += 20


    # =====================================================
    # TEMPERATURE
    # =====================================================

    if temperature is None:

        missing.append(
            "temperature"
        )

    else:

        if temperature < 35:

            signals.append({
                "vital": "temperature",
                "value": temperature,
                "severity": "high",
                "message": "Low temperature"
            })

            score += 30


        elif temperature >= 39:

            signals.append({
                "vital": "temperature",
                "value": temperature,
                "severity": "moderate",
                "message": "High temperature"
            })

            score += 20


    # =====================================================
    # LIMIT SCORE
    # =====================================================

    score = min(
        score,
        100
    )


    # =====================================================
    # RISK LEVEL
    # =====================================================

    if score >= 60:

        risk_level = "HIGH"

    elif score >= 30:

        risk_level = "MODERATE"

    elif score > 0:

        risk_level = "LOW"

    else:

        risk_level = "LOW"


    # =====================================================
    # STATUS
    # =====================================================

    if len(missing) >= 4:

        data_status = "INSUFFICIENT_DATA"

    elif len(missing) > 0:

        data_status = "PARTIAL_DATA"

    else:

        data_status = "COMPLETE"


    return {

        "risk_level": risk_level,

        "score": score,

        "signals": signals,

        "missing_data": missing,

        "data_status": data_status
    }