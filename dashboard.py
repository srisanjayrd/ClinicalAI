from flask import Flask, render_template, request
import requests


app = Flask(__name__)


# ============================================================
# FASTAPI URL
# ============================================================

FASTAPI_URL = "http://127.0.0.1:8000"


# ============================================================
# HOME / DASHBOARD
# ============================================================

@app.route("/", methods=["GET", "POST"])
def dashboard():

    patient_id = ""

    data = None

    error = None

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id",
            ""
        ).strip()

        if not patient_id:

            error = "Please enter a Patient ID."

        else:

            try:

                response = requests.get(
                    f"{FASTAPI_URL}/patient/{patient_id}/risk",
                    timeout=10
                )

                if response.status_code == 200:

                    data = response.json()

                elif response.status_code == 404:

                    error = "Patient not found."

                else:

                    try:

                        detail = response.json().get(
                            "detail",
                            "FastAPI returned an error."
                        )

                    except Exception:

                        detail = "FastAPI returned an error."

                    error = str(detail)

            except requests.exceptions.ConnectionError:

                error = (
                    "Unable to connect to FastAPI. "
                    "Please make sure FastAPI is running "
                    "on port 8000."
                )

            except requests.exceptions.Timeout:

                error = "FastAPI request timed out."

            except Exception as e:

                error = str(e)

    return render_template(
        "dashboard.html",
        patient_id=patient_id,
        data=data,
        error=error
    )


# ============================================================
# RUN FLASK
# ============================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )