"""
Collection Routes — Phase 2
REST API endpoints for social media acquisition.
Connects frontend requests to the collector service modules.
"""

from flask import Blueprint, request, jsonify, current_app
from app import db
from app.models import SocialPost
from app.services.reddit_collector  import collect_user_posts, collect_keyword_posts
from app.services.twitter_collector import collect_user_tweets, collect_keyword_tweets
from app.services.youtube_collector import (collect_channel_videos,
                                            collect_video_comments,
                                            collect_keyword_videos)
from app.services.metadata_extractor import extract_text_entities

collect_bp = Blueprint("collect", __name__)


# POST /api/collect/reddit/user
@collect_bp.route("/reddit/user", methods=["POST"])
def reddit_user():
    data = request.get_json()
    if not data.get("case_id") or not data.get("username"):
        return jsonify({"error": "case_id and username are required"}), 400
    result = collect_user_posts(
        case_id=data["case_id"], username=data["username"],
        investigator=data.get("investigator", "unknown"), limit=data.get("limit", 50),
    )
    return jsonify(result), 200 if result["success"] else 500


# POST /api/collect/reddit/keyword
@collect_bp.route("/reddit/keyword", methods=["POST"])
def reddit_keyword():
    data = request.get_json()
    if not data.get("case_id") or not data.get("keyword"):
        return jsonify({"error": "case_id and keyword are required"}), 400
    result = collect_keyword_posts(
        case_id=data["case_id"], keyword=data["keyword"],
        investigator=data.get("investigator", "unknown"),
        subreddit=data.get("subreddit", "all"), limit=data.get("limit", 50),
    )
    return jsonify(result), 200 if result["success"] else 500


# POST /api/collect/twitter/user
@collect_bp.route("/twitter/user", methods=["POST"])
def twitter_user():
    data = request.get_json()
    if not data.get("case_id") or not data.get("username"):
        return jsonify({"error": "case_id and username are required"}), 400
    result = collect_user_tweets(
        case_id=data["case_id"], username=data["username"],
        investigator=data.get("investigator", "unknown"), max_results=data.get("max_results", 100),
    )
    return jsonify(result), 200 if result["success"] else 500


# POST /api/collect/twitter/keyword
@collect_bp.route("/twitter/keyword", methods=["POST"])
def twitter_keyword():
    data = request.get_json()
    if not data.get("case_id") or not data.get("keyword"):
        return jsonify({"error": "case_id and keyword are required"}), 400
    result = collect_keyword_tweets(
        case_id=data["case_id"], keyword=data["keyword"],
        investigator=data.get("investigator", "unknown"), max_results=data.get("max_results", 100),
    )
    return jsonify(result), 200 if result["success"] else 500


# POST /api/collect/youtube/channel
@collect_bp.route("/youtube/channel", methods=["POST"])
def youtube_channel():
    data = request.get_json()
    if not data.get("case_id") or not data.get("channel_name"):
        return jsonify({"error": "case_id and channel_name are required"}), 400
    result = collect_channel_videos(
        case_id=data["case_id"], channel_name=data["channel_name"],
        investigator=data.get("investigator", "unknown"), max_results=data.get("max_results", 25),
    )
    return jsonify(result), 200 if result["success"] else 500


# POST /api/collect/youtube/comments
@collect_bp.route("/youtube/comments", methods=["POST"])
def youtube_comments():
    data = request.get_json()
    if not data.get("case_id") or not data.get("video_url"):
        return jsonify({"error": "case_id and video_url are required"}), 400
    result = collect_video_comments(
        case_id=data["case_id"], video_url=data["video_url"],
        investigator=data.get("investigator", "unknown"), max_results=data.get("max_results", 100),
    )
    return jsonify(result), 200 if result["success"] else 500


# POST /api/collect/youtube/keyword
@collect_bp.route("/youtube/keyword", methods=["POST"])
def youtube_keyword():
    data = request.get_json()
    if not data.get("case_id") or not data.get("keyword"):
        return jsonify({"error": "case_id and keyword are required"}), 400
    result = collect_keyword_videos(
        case_id=data["case_id"], keyword=data["keyword"],
        investigator=data.get("investigator", "unknown"), max_results=data.get("max_results", 25),
    )
    return jsonify(result), 200 if result["success"] else 500


# GET /api/collect/posts/<case_id>
@collect_bp.route("/posts/<int:case_id>", methods=["GET"])
def get_posts(case_id):
    platform = request.args.get("platform")
    query = SocialPost.query.filter_by(case_id=case_id)
    if platform:
        query = query.filter_by(platform=platform)
    posts = query.order_by(SocialPost.collected_at.desc()).all()
    return jsonify([p.to_dict() for p in posts])


# POST /api/collect/extract-entities
@collect_bp.route("/extract-entities", methods=["POST"])
def extract_entities():
    data = request.get_json()
    if not data.get("text"):
        return jsonify({"error": "text is required"}), 400
    entities = extract_text_entities(data["text"])
    return jsonify({"success": True, "entities": entities})


# ─── Forensic Web Capture ─────────────────────────────────────────────────────

# POST /api/collect/capture
@collect_bp.route("/capture", methods=["POST"])
def capture_page():
    """
    Forensic web acquisition of any URL.
    Captures screenshot, HTML source, metadata and chain of custody.
    Body: { case_id, post_id, url, investigator }
    """
    import os
    from flask import current_app
    from app.services.web_capture import capture_page as do_capture

    data = request.get_json()
    if not data.get("case_id") or not data.get("url"):
        return jsonify({"error": "case_id and url are required"}), 400

    evidence_dir = current_app.config.get("EVIDENCE_DIR", "evidence")
    result = do_capture(
        case_id      = data["case_id"],
        post_id      = data.get("post_id", 0),
        url          = data["url"],
        investigator = data.get("investigator", "unknown"),
        evidence_dir = evidence_dir,
    )
    return jsonify(result), 200 if result["success"] else 500


# ─── Manual Evidence Upload ───────────────────────────────────────────────────

# POST /api/collect/upload-evidence
@collect_bp.route("/upload-evidence", methods=["POST"])
def upload_evidence():
    """
    Upload manually captured screenshot or screen recording as forensic evidence.
    Automatically generates SHA-256 + MD5 hashes, timestamp, chain of custody.

    Form data (multipart):
        file        — screenshot or screen recording file
        case_id     — investigation case ID
        post_id     — social post ID (optional, use 0 if standalone)
        url         — URL the investigator visited and captured
        investigator— name of investigator
        notes       — optional notes about the capture
    """
    import os
    from flask import current_app
    from app.services.evidence_upload import upload_evidence as do_upload

    # Get form fields
    case_id     = request.form.get("case_id", type=int)
    post_id     = request.form.get("post_id", 0, type=int)
    url         = request.form.get("url", "")
    investigator= request.form.get("investigator", "unknown")
    notes       = request.form.get("notes", "")

    if not case_id:
        return jsonify({"error": "case_id is required"}), 400
    if not url:
        return jsonify({"error": "url is required"}), 400
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file         = request.files["file"]
    evidence_dir = current_app.config.get("EVIDENCE_DIR", "evidence")

    result = do_upload(
        case_id      = case_id,
        post_id      = post_id,
        file         = file,
        url          = url,
        investigator = investigator,
        notes        = notes,
        evidence_dir = evidence_dir,
    )
    return jsonify(result), 200 if result["success"] else 400


# GET /api/collect/evidence/<case_id>
@collect_bp.route("/evidence/<int:case_id>", methods=["GET"])
def get_evidence(case_id):
    """Get all uploaded evidence files for a case."""
    from app.models import MediaFile, SocialPost
    files = MediaFile.query.join(SocialPost)\
                           .filter(SocialPost.case_id == case_id)\
                           .all()
    return jsonify([f.to_dict() for f in files])
