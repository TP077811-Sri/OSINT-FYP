from flask import Blueprint, request, jsonify
from app import db
from app.models import OSINTResult, AuditLog

osint_bp = Blueprint("osint", __name__)

# POST /api/osint/email
@osint_bp.route("/email", methods=["POST"])
def lookup_email():
    data = request.get_json()
    return jsonify({"message": "Email lookup — Phase 3", "query": data.get("email")}), 200

# POST /api/osint/domain
@osint_bp.route("/domain", methods=["POST"])
def lookup_domain():
    data = request.get_json()
    return jsonify({"message": "Domain lookup — Phase 3", "query": data.get("domain")}), 200

# POST /api/osint/ip
@osint_bp.route("/ip", methods=["POST"])
def lookup_ip():
    data = request.get_json()
    return jsonify({"message": "IP lookup — Phase 3", "query": data.get("ip")}), 200

# POST /api/osint/phone
@osint_bp.route("/phone", methods=["POST"])
def lookup_phone():
    data = request.get_json()
    return jsonify({"message": "Phone lookup — Phase 3", "query": data.get("phone")}), 200

# POST /api/osint/threat
@osint_bp.route("/threat", methods=["POST"])
def lookup_threat():
    data = request.get_json()
    return jsonify({"message": "Threat lookup — Phase 3", "query": data.get("value")}), 200

# GET /api/osint/results/<case_id>
@osint_bp.route("/results/<int:case_id>", methods=["GET"])
def get_results(case_id):
    results = OSINTResult.query.filter_by(case_id=case_id)\
                               .order_by(OSINTResult.queried_at.desc()).all()
    return jsonify([r.to_dict() for r in results])
