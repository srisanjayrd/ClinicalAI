from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    jsonify
)

import requests


app = Flask(__name__)

# ======================================================
# FASTAPI URL
# ======================================================

FASTAPI_URL = "http://127.0.0.1:8000"


# ======================================================
# HOME
# ======================================================

@app.route("/")
def home():

    return render_template(
        "patient_form.html"
    )


# ======================================================
# CREATE PATIENT
# ======================================================

@app.route(
    "/create-patient",
    methods=["POST"]
)
def create_patient():

    data = {

        "name": request.form.get(
            "name",
            ""
        ),

        "age": int(
            request.form.get(
                "age",
                0
            )
        ),

        "gender": request.form.get(
            "gender",
            ""
        ),

        "symptoms": request.form.get(
            "symptoms",
            ""
        ),

        "medical_history": request.form.get(
            "medical_history",
            ""
        ),

        "medications": request.form.get(
            "medications",
            ""
        ),

        "observations": request.form.get(
            "observations",
            ""
        )
    }

    try:

        response = requests.post(

            f"{FASTAPI_URL}/patients",

            json=data,

            timeout=10
        )

        if response.status_code != 200:

            return (
                f"FastAPI error: "
                f"{response.text}",
                500
            )

        result = response.json()

        patient_id = result[
            "patient_id"
        ]

        return redirect(
            url_for(
                "patient_created",
                patient_id=patient_id
            )
        )

    except requests.exceptions.RequestException as e:

        return (
            f"Could not connect to FastAPI: {e}",
            500
        )


# ======================================================
# PATIENT CREATED
# ======================================================

@app.route(
    "/patient-created/<patient_id>"
)
def patient_created(
    patient_id
):

    return render_template(
        "patient_created.html",
        patient_id=patient_id
    )


# ======================================================
# DASHBOARD
# ======================================================

@app.route(
    "/dashboard"
)
def dashboard():

    patient_id = request.args.get(
        "patient_id",
        ""
    )

    return render_template(
        "dashboard.html",
        patient_id=patient_id
    )


# ======================================================
# LOAD PATIENT + ASSESSMENT
# ======================================================

@app.route(
    "/api/assessment/<patient_id>"
)
def assessment(
    patient_id
):

    try:

        response = requests.get(

            f"{FASTAPI_URL}/patients/"
            f"{patient_id}/assessment",

            timeout=15
        )

        return (
            jsonify(
                response.json()
            ),
            response.status_code
        )

    except requests.exceptions.RequestException as e:

        return jsonify({

            "success": False,

            "error":
            f"FastAPI connection error: {str(e)}"

        }), 500


# ======================================================
# UPLOAD DOCUMENT
# ======================================================

@app.route(
    "/upload-document",
    methods=["POST"]
)
def upload_document():

    patient_id = request.form.get(
        "patient_id"
    )

    file = request.files.get(
        "file"
    )

    text_content = request.form.get(
        "text_content",
        ""
    )

    if not patient_id:

        return jsonify({

            "success": False,

            "error":
            "Patient ID is required"

        }), 400

    # --------------------------------------------------
    # FILE
    # --------------------------------------------------

    files = None

    if file and file.filename:

        files = {

            "file": (
                file.filename,

                file.stream,

                file.content_type
            )
        }

    data = {

        "text_content":
        text_content
    }

    try:

        response = requests.post(

            f"{FASTAPI_URL}/patients/"
            f"{patient_id}/documents",

            files=files,

            data=data,

            timeout=30
        )

        return (
            jsonify(
                response.json()
            ),
            response.status_code
        )

    except requests.exceptions.RequestException as e:

        return jsonify({

            "success": False,

            "error":
            f"FastAPI connection error: {str(e)}"

        }), 500


# ======================================================
# LIST DOCUMENTS
# ======================================================

@app.route(
    "/api/documents/<patient_id>"
)
def documents(
    patient_id
):

    try:

        response = requests.get(

            f"{FASTAPI_URL}/patients/"
            f"{patient_id}/documents",

            timeout=10
        )

        return (
            jsonify(
                response.json()
            ),
            response.status_code
        )

    except requests.exceptions.RequestException as e:

        return jsonify({

            "success": False,

            "error": str(e)

        }), 500


# ======================================================
# RUN FLASK
# ======================================================

if __name__ == "__main__":

    print(
        "\n=============================================="
    )

    print(
        "   CLINICAL AI DECISION SUPPORT SYSTEM"
    )

    print(
        "=============================================="
    )

    print(
        "   Flask Dashboard"
    )

    print(
        "   http://127.0.0.1:5000"
    )

    print(
        "\n   FastAPI Backend"
    )

    print(
        "   http://127.0.0.1:8000"
    )

    print(
        "\n=============================================="
    )

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
@app.route("/upload")
def upload_page():

    return render_template(
        "upload.html"
    )


@app.route(
    "/api/upload/<patient_id>",
    methods=["POST"]
)
def upload_to_fastapi(patient_id):

    file = request.files.get("file")

    if not file:
        return jsonify({
            "error": "No file selected"
        }), 400

    try:

        response = requests.post(
            f"{FASTAPI_URL}/patient/{patient_id}/upload",
            files={
                "file": (
                    file.filename,
                    file.stream,
                    file.content_type
                )
            },
            timeout=60
        )

        return (
            jsonify(response.json()),
            response.status_code
        )

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


@app.route(
    "/api/documents/<patient_id>"
)
def get_documents_from_fastapi(patient_id):

    try:

        response = requests.get(
            f"{FASTAPI_URL}/patient/{patient_id}/documents",
            timeout=10
        )

        return (
            jsonify(response.json()),
            response.status_code
        )

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


@app.route(
    "/api/save-text/<patient_id>",
    methods=["POST"]
)
def save_text_to_fastapi(patient_id):

    data = request.get_json()

    text = data.get(
        "text_content",
        ""
    )

    if not text.strip():

        return jsonify({
            "error": "Text is empty"
        }), 400

    # Your current FastAPI version expects a file,
    # so convert the text into a TXT upload.

    from io import BytesIO

    text_file = BytesIO(
        text.encode("utf-8")
    )

    try:

        response = requests.post(

            f"{FASTAPI_URL}/patient/"
            f"{patient_id}/upload",

            files={
                "file": (
                    "clinical_note.txt",
                    text_file,
                    "text/plain"
                )
            },

            timeout=30
        )

        return (
            jsonify(response.json()),
            response.status_code
        )

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500