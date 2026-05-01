"""
Metadata Extractor — Phase 2
Extracts EXIF metadata from collected media files.
Extracts embedded entities from post text (emails, phones, URLs, IPs).
Hashes all files with both SHA-256 and MD5 for forensic integrity.
Satisfies: Objective 2 — metadata extraction from acquired media content.
"""

import os
import re
import requests
from datetime import datetime
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from app import db
from app.models import MediaFile, AuditLog
from app.utils.hashing import hash_file_both


# ─── Regex patterns for entity extraction from text ──────────────────────────
EMAIL_PATTERN   = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_PATTERN   = re.compile(r"(?:\+?(\d{1,3}))?[-. (]*(\d{3})[-. )]*(\d{3})[-. ]*(\d{4})")
URL_PATTERN     = re.compile(r"https?://[^\s]+")
IP_PATTERN      = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
HASHTAG_PATTERN = re.compile(r"#\w+")
MENTION_PATTERN = re.compile(r"@\w+")


def extract_text_entities(text: str) -> dict:
    """
    Extract embedded entities from post text content.
    Used to find hidden emails, phone numbers, IPs, URLs in posts.

    Returns dict of found entities by type.
    """
    if not text:
        return {}

    return {
        "emails":   EMAIL_PATTERN.findall(text),
        "phones":   [m.group() for m in PHONE_PATTERN.finditer(text)],
        "urls":     URL_PATTERN.findall(text),
        "ips":      IP_PATTERN.findall(text),
        "hashtags": HASHTAG_PATTERN.findall(text),
        "mentions": MENTION_PATTERN.findall(text),
    }


def extract_exif_from_image(image_path: str) -> dict:
    """
    Extract EXIF metadata from an image file.
    Returns GPS coordinates, device info, timestamps, and full raw EXIF.

    Args:
        image_path: Path to the image file on disk

    Returns:
        Dict containing all extractable EXIF fields
    """
    result = {
        "gps_latitude":  None,
        "gps_longitude": None,
        "device_make":   None,
        "device_model":  None,
        "captured_at":   None,
        "raw_exif":      {},
    }

    try:
        image = Image.open(image_path)
        exif_data = image._getexif()

        if not exif_data:
            return result

        # Parse each EXIF tag
        parsed = {}
        gps_info = {}

        for tag_id, value in exif_data.items():
            tag = TAGS.get(tag_id, tag_id)

            if tag == "GPSInfo":
                for gps_tag_id, gps_value in value.items():
                    gps_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                    gps_info[gps_tag] = gps_value
            else:
                # Convert bytes to string for JSON serialisation
                if isinstance(value, bytes):
                    try:
                        value = value.decode("utf-8", errors="ignore")
                    except Exception:
                        value = str(value)
                parsed[str(tag)] = str(value) if not isinstance(value, (str, int, float)) else value

        # Extract GPS coordinates
        if gps_info:
            lat = _convert_gps(gps_info.get("GPSLatitude"), gps_info.get("GPSLatitudeRef"))
            lon = _convert_gps(gps_info.get("GPSLongitude"), gps_info.get("GPSLongitudeRef"))
            result["gps_latitude"]  = lat
            result["gps_longitude"] = lon

        # Extract device info
        result["device_make"]  = parsed.get("Make")
        result["device_model"] = parsed.get("Model")

        # Extract capture timestamp
        date_str = parsed.get("DateTimeOriginal") or parsed.get("DateTime")
        if date_str:
            try:
                result["captured_at"] = datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S")
            except Exception:
                pass

        result["raw_exif"] = parsed

    except Exception as e:
        result["error"] = str(e)

    return result


def download_and_extract(case_id: int, post_id: int, image_url: str,
                         evidence_dir: str) -> dict:
    """
    Download an image from a URL, save it to evidence directory,
    extract EXIF metadata, and hash the file.

    Args:
        case_id:      Investigation case ID
        post_id:      SocialPost ID this media belongs to
        image_url:    URL of the image to download
        evidence_dir: Directory to save the downloaded file

    Returns:
        Dict with file info and extracted metadata
    """
    try:
        # Download the image
        response = requests.get(image_url, timeout=10, stream=True)
        response.raise_for_status()

        # Determine file extension from content type
        content_type = response.headers.get("Content-Type", "image/jpeg")
        ext = content_type.split("/")[-1].split(";")[0]
        if ext not in ["jpeg", "jpg", "png", "gif", "webp"]:
            ext = "jpg"

        # Save to evidence directory
        os.makedirs(evidence_dir, exist_ok=True)
        filename  = f"case{case_id}_post{post_id}_{len(os.listdir(evidence_dir))}.{ext}"
        file_path = os.path.join(evidence_dir, filename)

        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        # Hash the file
        hashes    = hash_file_both(file_path)
        file_size = os.path.getsize(file_path)

        # Extract EXIF
        exif = extract_exif_from_image(file_path)

        # Save to MediaFile table
        media = MediaFile(
            post_id           = post_id,
            file_path         = file_path,
            file_type         = "image",
            file_size         = file_size,
            evidence_hash     = hashes["sha256"],
            evidence_hash_md5 = hashes["md5"],
            gps_latitude      = exif.get("gps_latitude"),
            gps_longitude     = exif.get("gps_longitude"),
            device_make       = exif.get("device_make"),
            device_model      = exif.get("device_model"),
            captured_at       = exif.get("captured_at"),
            raw_exif          = exif.get("raw_exif"),
        )
        db.session.add(media)
        db.session.commit()

        return {
            "success":    True,
            "file_path":  file_path,
            "file_size":  file_size,
            "sha256":     hashes["sha256"],
            "md5":        hashes["md5"],
            "exif":       exif,
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


def _convert_gps(coord, ref) -> float:
    """Convert GPS EXIF coordinates to decimal degrees."""
    if not coord or not ref:
        return None
    try:
        degrees = float(coord[0])
        minutes = float(coord[1])
        seconds = float(coord[2])
        decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
        if ref in ["S", "W"]:
            decimal = -decimal
        return round(decimal, 7)
    except Exception:
        return None
