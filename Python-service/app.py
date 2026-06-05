import os

from dotenv import load_dotenv
from flask import Flask, jsonify, send_file
import requests

from api_client import BackendApiClient
from pdf_generator import generate_student_report_pdf

load_dotenv()

app = Flask(__name__)
api_client = BackendApiClient()


@app.route("/api/v1/students/<int:student_id>/report", methods=["GET"])
def get_student_report(student_id):
    try:
        student = api_client.get_student(student_id)
        pdf_buffer = generate_student_report_pdf(student)
        filename = f"student_{student_id}_report.pdf"
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename,
        )
    except requests.HTTPError as error:
        status_code = error.response.status_code if error.response is not None else 502
        message = "Failed to fetch student data from backend API"
        if error.response is not None:
            try:
                payload = error.response.json()
                message = payload.get("error", message)
            except ValueError:
                message = error.response.text or message
        return jsonify({"error": message}), status_code
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5008))
    app.run(host="0.0.0.0", port=port, debug=True)
