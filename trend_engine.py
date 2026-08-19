from typing import List


# =========================================================
# BASIC TREND CALCULATION
# =========================================================

def calculate_trend(values: List[float]):

    if values is None or len(values) == 0:

        return {
            "status": "insufficient_data",
            "baseline": None,
            "current": None,
            "change": None,
            "change_percent": None,
            "direction": "unknown",
            "trend": "unknown"
        }


    if len(values) == 1:

        return {
            "status": "insufficient_data",
            "baseline": values[0],
            "current": values[0],
            "change": 0,
            "change_percent": 0,
            "direction": "stable",
            "trend": "single_measurement"
        }


    baseline = values[0]

    current = values[-1]

    change = current - baseline


    if baseline != 0:

        change_percent = (
            change / abs(baseline)
        ) * 100

    else:

        change_percent = 0


    # -----------------------------------------------------
    # DIRECTION
    # -----------------------------------------------------

    if change_percent > 5:

        direction = "increasing"

    elif change_percent < -5:

        direction = "decreasing"

    else:

        direction = "stable"


    # -----------------------------------------------------
    # TREND
    # -----------------------------------------------------

    if len(values) >= 4:

        first_half = sum(
            values[:len(values)//2]
        ) / (len(values)//2)

        second_half = sum(
            values[len(values)//2:]
        ) / len(values[len(values)//2:])


        difference = (
            second_half - first_half
        )


        if abs(difference) < 0.05:

            trend = "stable"

        elif difference > 0:

            trend = "progressive_increase"

        else:

            trend = "progressive_decrease"

    else:

        trend = direction


    # -----------------------------------------------------
    # DETERIORATION
    # -----------------------------------------------------

    deterioration = False

    if abs(change_percent) >= 20:

        deterioration = True


    return {

        "status": "success",

        "baseline": round(
            baseline,
            2
        ),

        "current": round(
            current,
            2
        ),

        "change": round(
            change,
            2
        ),

        "change_percent": round(
            change_percent,
            2
        ),

        "direction": direction,

        "trend": trend,

        "deterioration": deterioration
    }