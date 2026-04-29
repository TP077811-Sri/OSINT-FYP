from flask import Blueprint, request, jsonify, send_file
from app.models import Report

reports_bp = Blueprint("reports", __name__)

# POST /api/reports/<case_id> — generate PDF
@reports_bp.route("/<int:case_id>", methods=["POST"])
def generate_report(case_id):
    return jsonify({"message": "Report generator — Phase 5", "case_id": case_id}), 200

# GET /api/reports/<case_id> — list reports for case
@reports_bp.route("/<int:case_id>", methods=["GET"])
def get_reports(case_id):
    reports = Report.query.filter_by(case_id=case_id).all()
    return jsonify([r.to_dict() for r in reports])

# GET /api/reports/download/<report_id> — download PDF
@reports_bp.route("/download/<int:report_id>", methods=["GET"])
def download_report(report_id):
    report = Report.query.get_or_404(report_id)
    return send_file(report.file_path, as_attachment=True)
