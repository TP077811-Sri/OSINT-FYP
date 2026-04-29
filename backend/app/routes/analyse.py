from flask import Blueprint, request, jsonify
from app.models import AIAnalysis, Entity, EntityLink

analyse_bp = Blueprint("analyse", __name__)

# POST /api/analyse/<case_id> — run all AI on a case
@analyse_bp.route("/<int:case_id>", methods=["POST"])
def run_analysis(case_id):
    return jsonify({"message": "AI analysis pipeline — Phase 4", "case_id": case_id}), 200

# GET /api/analyse/results/<case_id>
@analyse_bp.route("/results/<int:case_id>", methods=["GET"])
def get_analysis(case_id):
    results = AIAnalysis.query.filter_by(case_id=case_id).all()
    return jsonify([r.to_dict() for r in results])

# GET /api/analyse/graph/<case_id> — entity correlation graph data
@analyse_bp.route("/graph/<int:case_id>", methods=["GET"])
def get_graph(case_id):
    nodes = Entity.query.filter_by(case_id=case_id).all()
    edges = EntityLink.query.filter_by(case_id=case_id).all()
    return jsonify({
        "nodes": [n.to_dict() for n in nodes],
        "edges": [e.to_dict() for e in edges],
    })
