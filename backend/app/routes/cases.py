from flask import Blueprint, request, jsonify
from app import db
from app.models import Case, Target, AuditLog

cases_bp = Blueprint("cases", __name__)


# GET /api/cases — list all cases
@cases_bp.route("/", methods=["GET"])
def get_cases():
    cases = Case.query.order_by(Case.created_at.desc()).all()
    return jsonify([c.to_dict() for c in cases])


# POST /api/cases — create new case
@cases_bp.route("/", methods=["POST"])
def create_case():
    data = request.get_json()
    case = Case(
        title=data["title"],
        description=data.get("description", ""),
        investigator=data["investigator"],
    )
    db.session.add(case)
    db.session.flush()  # get case.id before commit

    # Add target if provided
    if data.get("target"):
        t = data["target"]
        target = Target(
            case_id=case.id,
            name=t.get("name"),
            username=t.get("username"),
            email=t.get("email"),
            phone=t.get("phone"),
            domain=t.get("domain"),
            ip_address=t.get("ip_address"),
        )
        db.session.add(target)

    # Audit log
    log = AuditLog(
        case_id=case.id,
        action="case_created",
        performed_by=data["investigator"],
        notes=f"Case '{data['title']}' created",
    )
    db.session.add(log)
    db.session.commit()
    return jsonify(case.to_dict()), 201


# GET /api/cases/<id> — get single case with all data
@cases_bp.route("/<int:case_id>", methods=["GET"])
def get_case(case_id):
    case = Case.query.get_or_404(case_id)
    data = case.to_dict()
    data["targets"]   = [t.to_dict() for t in case.targets]
    data["post_count"] = len(case.posts)
    data["osint_count"] = len(case.osint_results)
    return jsonify(data)


# PATCH /api/cases/<id> — update case status
@cases_bp.route("/<int:case_id>", methods=["PATCH"])
def update_case(case_id):
    case = Case.query.get_or_404(case_id)
    data = request.get_json()
    if "status" in data:
        case.status = data["status"]
    if "description" in data:
        case.description = data["description"]
    db.session.commit()
    return jsonify(case.to_dict())


# DELETE /api/cases/<id> — delete case
@cases_bp.route("/<int:case_id>", methods=["DELETE"])
def delete_case(case_id):
    case = Case.query.get_or_404(case_id)
    db.session.delete(case)
    db.session.commit()
    return jsonify({"message": "Case deleted"})


# GET /api/cases/<id>/audit — get audit log for a case
@cases_bp.route("/<int:case_id>/audit", methods=["GET"])
def get_audit(case_id):
    logs = AuditLog.query.filter_by(case_id=case_id)\
                         .order_by(AuditLog.timestamp.desc()).all()
    return jsonify([l.to_dict() for l in logs])
