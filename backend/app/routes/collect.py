from flask import Blueprint, request, jsonify
from app import db
from app.models import AuditLog

collect_bp = Blueprint("collect", __name__)

# These routes call the social media service modules (built in Phase 2)
# Each route: receives a target + case_id, calls the service, saves to DB

# POST /api/collect/reddit
@collect_bp.route("/reddit", methods=["POST"])
def collect_reddit():
    # Full implementation in Phase 2
    data = request.get_json()
    return jsonify({"message": "Reddit collector — Phase 2", "case_id": data.get("case_id")}), 200

# POST /api/collect/twitter
@collect_bp.route("/twitter", methods=["POST"])
def collect_twitter():
    data = request.get_json()
    return jsonify({"message": "Twitter collector — Phase 2", "case_id": data.get("case_id")}), 200

# POST /api/collect/youtube
@collect_bp.route("/youtube", methods=["POST"])
def collect_youtube():
    data = request.get_json()
    return jsonify({"message": "YouTube collector — Phase 2", "case_id": data.get("case_id")}), 200

# GET /api/collect/posts/<case_id>
@collect_bp.route("/posts/<int:case_id>", methods=["GET"])
def get_posts(case_id):
    from app.models import SocialPost
    posts = SocialPost.query.filter_by(case_id=case_id)\
                            .order_by(SocialPost.collected_at.desc()).all()
    return jsonify([p.to_dict() for p in posts])
