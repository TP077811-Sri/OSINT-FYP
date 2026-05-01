"""
Evidence Upload Service — Phase 2 Extension
Handles manual evidence upload from investigators.

Workflow:
1. Investigator visits URL in their real browser
2. Takes screenshot or screen recording manually
3. Uploads file to this endpoint with URL and case details
4. System automatically generates SHA-256 + MD5 hashes,
   timestamp, chain of custody document

This is more forensically defensible than automated capture because:
- Investigator personally witnessed the content
- No automated tool rendering artifacts
- Matches real investigator workflow

Satisfies: Objective 2 — metadata extraction
           Objective 3 — organised forensic evidence with chain of custody
"""

import os
import json
import mimetypes
from datetime import datetime, timezone
from werkzeug.utils import secure_filename
from app import db
from app.models import MediaFile, AuditLog
from app.utils.hashing import hash_file_both

# Allowed file types for evidence upload
ALLOWED_EXTENSIONS = {
    "png", "jpg", "jpeg", "gif", "webp",  # screenshots
    "mp4", "webm", "avi", "mov",           # screen recordings
    "pdf",                                  # PDF evidence
}


def allowed_file(filename: str) -> bool:
    return "." in filename and \
           filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def upload_evidence(case_id: int, post_id: int, file,
                    url: str, investigator: str,
                    notes: str, evidence_dir: str) -> dict:
    """
    Accept a manually captured screenshot or recording as forensic evidence.
    Generates SHA-256 + MD5 hashes, timestamp, and chain of custody document.

    Args:
        case_id:      Investigation case ID
        post_id:      SocialPost ID this evidence belongs to (0 if standalone)
        file:         Uploaded file object from Flask request.files
        url:          URL the investigator visited and captured
        investigator: Name of investigator who captured the evidence
        notes:        Optional notes about what was captured
        evidence_dir: Base directory to save evidence files

    Returns:
        Dict with upload results including hashes and chain of custody
    """
    if not file or file.filename == "":
        return {"success": False, "error": "No file provided"}

    if not allowed_file(file.filename):
        return {
            "success": False,
            "error":   f"File type not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        }

    # Secure the filename and add timestamp to avoid conflicts
    timestamp     = datetime.now(timezone.utc)
    timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
    original_name = secure_filename(file.filename)
    ext           = original_name.rsplit(".", 1)[1].lower()
    safe_filename = f"evidence_case{case_id}_{timestamp_str}.{ext}"

    # Create evidence directory
    save_dir = os.path.join(evidence_dir, f"case{case_id}", "uploads")
    os.makedirs(save_dir, exist_ok=True)
    file_path = os.path.join(save_dir, safe_filename)

    # Save the uploaded file
    file.save(file_path)
    file_size = os.path.getsize(file_path)

    # Generate both SHA-256 and MD5 hashes
    hashes = hash_file_both(file_path)

    # Determine file type
    mime_type = mimetypes.guess_type(file_path)[0] or "unknown"
    if mime_type.startswith("image"):
        file_type = "screenshot"
    elif mime_type.startswith("video"):
        file_type = "screen_recording"
    else:
        file_type = "document"

    # Generate chain of custody document
    custody = {
        "case_id":       case_id,
        "post_id":       post_id,
        "evidence_type": file_type,
        "original_name": original_name,
        "saved_as":      safe_filename,
        "file_path":     file_path,
        "file_size_bytes": file_size,
        "url_captured":  url,
        "captured_by":   investigator,
        "captured_at":   timestamp.isoformat(),
        "notes":         notes,
        "integrity": {
            "sha256": hashes["sha256"],
            "md5":    hashes["md5"],
            "verified_at": timestamp.isoformat(),
        },
        "instructions": (
            "To verify evidence integrity, compute the SHA-256 hash of the "
            "file and compare it to the value recorded above. Any difference "
            "indicates the file has been modified after collection."
        ),
    }

    custody_path = os.path.join(save_dir, f"custody_case{case_id}_{timestamp_str}.json")
    with open(custody_path, "w", encoding="utf-8") as f:
        json.dump(custody, f, indent=2)

    # Save to MediaFile table
    try:
        media = MediaFile(
            post_id           = post_id if post_id else None,
            file_path         = file_path,
            file_type         = file_type,
            file_size         = file_size,
            evidence_hash     = hashes["sha256"],
            evidence_hash_md5 = hashes["md5"],
        )
        db.session.add(media)
        db.session.commit()
        media_id = media.id
    except Exception as e:
        db.session.rollback()
        media_id = None

    # Audit log
    try:
        db.session.rollback()
        log = AuditLog(
            case_id      = case_id,
            action       = "evidence_uploaded",
            performed_by = investigator,
            target_value = url,
            evidence_hash= hashes["sha256"],
            notes        = f"Manual evidence upload: {original_name} | {notes}",
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        db.session.rollback()

    return {
        "success":       True,
        "file_type":     file_type,
        "original_name": original_name,
        "saved_as":      safe_filename,
        "file_path":     file_path,
        "file_size":     file_size,
        "url":           url,
        "captured_at":   timestamp.isoformat(),
        "investigator":  investigator,
        "hashes": {
            "sha256": hashes["sha256"],
            "md5":    hashes["md5"],
        },
        "custody_file":  custody_path,
        "media_id":      media_id,
        "message":       "Evidence uploaded and hashed successfully. Chain of custody document generated.",
    }
