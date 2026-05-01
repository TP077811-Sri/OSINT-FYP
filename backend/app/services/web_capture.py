"""
Forensic Web Capture — Phase 2 Extension
Captures web pages as forensic evidence using headless Chromium browser.
Saves full page screenshot, HTML source, HTTP headers, and metadata.
Hashes all captured files with SHA-256 and MD5 for chain of custody.

Satisfies: Objective 2 — metadata extraction and evidence preservation
           Objective 3 — organised forensic evidence collection

This mimics professional forensic web acquisition tools like:
- Forensic Browser
- Belkasoft Evidence Center
- Magnet AXIOM Web Artifacts
"""

import os
import json
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
from app import db
from app.models import MediaFile, AuditLog
from app.utils.hashing import hash_file_both, hash_both


def capture_page(case_id: int, post_id: int, url: str,
                 investigator: str, evidence_dir: str) -> dict:
    """
    Perform forensic web acquisition of a URL.
    Captures screenshot, HTML source, page metadata, and HTTP headers.
    Hashes all captured files with SHA-256 and MD5.

    Args:
        case_id:      Investigation case ID
        post_id:      SocialPost ID this capture belongs to
        url:          URL to capture
        investigator: Name of investigator performing capture
        evidence_dir: Directory to save evidence files

    Returns:
        Dict with capture results including file paths and hashes
    """
    # Create evidence subdirectory for this capture
    capture_dir = os.path.join(evidence_dir, f"case{case_id}", f"post{post_id}")
    os.makedirs(capture_dir, exist_ok=True)

    timestamp     = datetime.now(timezone.utc)
    timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
    result        = {
        "success":      False,
        "url":          url,
        "captured_at":  timestamp.isoformat(),
        "investigator": investigator,
        "files":        {},
        "hashes":       {},
        "errors":       [],
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport           = {"width": 1280, "height": 900},
            user_agent         = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            ignore_https_errors= True,
        )
        page = context.new_page()

        # Capture HTTP headers
        headers_captured = {}
        def handle_response(response):
            if response.url == url or response.url.startswith(url.split("?")[0]):
                try:
                    headers_captured.update(dict(response.headers))
                except Exception:
                    pass

        page.on("response", handle_response)

        try:
            # Navigate to the page
            page.goto(url, wait_until="networkidle", timeout=30000)

            # ── 1. Full page screenshot ───────────────────────────────────
            screenshot_path = os.path.join(capture_dir, f"screenshot_{timestamp_str}.png")
            page.screenshot(path=screenshot_path, full_page=True)
            screenshot_hashes = hash_file_both(screenshot_path)
            result["files"]["screenshot"]        = screenshot_path
            result["hashes"]["screenshot_sha256"] = screenshot_hashes["sha256"]
            result["hashes"]["screenshot_md5"]    = screenshot_hashes["md5"]

            # Save screenshot to MediaFile table
            _save_media_file(
                post_id       = post_id,
                file_path     = screenshot_path,
                file_type     = "screenshot",
                file_size     = os.path.getsize(screenshot_path),
                hashes        = screenshot_hashes,
            )

            # ── 2. HTML source ────────────────────────────────────────────
            html_content = page.content()
            html_path    = os.path.join(capture_dir, f"source_{timestamp_str}.html")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            html_hashes = hash_file_both(html_path)
            result["files"]["html"]        = html_path
            result["hashes"]["html_sha256"] = html_hashes["sha256"]
            result["hashes"]["html_md5"]    = html_hashes["md5"]

            # ── 3. Page metadata ──────────────────────────────────────────
            page_title = page.title()
            page_url   = page.url  # final URL after any redirects

            metadata = {
                "original_url":  url,
                "final_url":     page_url,
                "page_title":    page_title,
                "captured_at":   timestamp.isoformat(),
                "captured_by":   investigator,
                "browser":       "Chromium (Playwright)",
                "viewport":      "1280x900",
                "http_headers":  headers_captured,
            }

            metadata_path = os.path.join(capture_dir, f"metadata_{timestamp_str}.json")
            with open(metadata_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2)
            metadata_hashes = hash_both(metadata)
            result["files"]["metadata"]        = metadata_path
            result["hashes"]["metadata_sha256"] = metadata_hashes["sha256"]
            result["hashes"]["metadata_md5"]    = metadata_hashes["md5"]

            # ── 4. Chain of custody summary ───────────────────────────────
            custody = {
                "case_id":        case_id,
                "post_id":        post_id,
                "url":            url,
                "captured_at":    timestamp.isoformat(),
                "captured_by":    investigator,
                "screenshot":     {
                    "path":   screenshot_path,
                    "sha256": screenshot_hashes["sha256"],
                    "md5":    screenshot_hashes["md5"],
                },
                "html_source":    {
                    "path":   html_path,
                    "sha256": html_hashes["sha256"],
                    "md5":    html_hashes["md5"],
                },
                "metadata":       {
                    "path":   metadata_path,
                    "sha256": metadata_hashes["sha256"],
                    "md5":    metadata_hashes["md5"],
                },
            }

            custody_path = os.path.join(capture_dir, f"custody_{timestamp_str}.json")
            with open(custody_path, "w", encoding="utf-8") as f:
                json.dump(custody, f, indent=2)

            result["files"]["custody"] = custody_path
            result["page_title"]       = page_title
            result["final_url"]        = page_url
            result["success"]          = True

            # Audit log
            _log_audit(case_id, investigator, url, screenshot_hashes["sha256"])

        except Exception as e:
            result["errors"].append(str(e))
        finally:
            browser.close()

    return result


def capture_youtube_video(case_id: int, post_id: int, video_url: str,
                          investigator: str, evidence_dir: str) -> dict:
    """Forensic capture of a YouTube video page."""
    return capture_page(case_id, post_id, video_url, investigator, evidence_dir)


def capture_reddit_post(case_id: int, post_id: int, post_url: str,
                        investigator: str, evidence_dir: str) -> dict:
    """Forensic capture of a Reddit post page."""
    return capture_page(case_id, post_id, post_url, investigator, evidence_dir)


def capture_twitter_post(case_id: int, post_id: int, tweet_url: str,
                         investigator: str, evidence_dir: str) -> dict:
    """Forensic capture of a Twitter/X post page."""
    return capture_page(case_id, post_id, tweet_url, investigator, evidence_dir)


def _save_media_file(post_id, file_path, file_type, file_size, hashes):
    """Save captured file record to MediaFile table."""
    try:
        media = MediaFile(
            post_id           = post_id,
            file_path         = file_path,
            file_type         = file_type,
            file_size         = file_size,
            evidence_hash     = hashes["sha256"],
            evidence_hash_md5 = hashes["md5"],
        )
        db.session.add(media)
        db.session.commit()
    except Exception as e:
        db.session.rollback()


def _log_audit(case_id, investigator, url, sha256_hash):
    """Log forensic capture to audit trail."""
    try:
        db.session.rollback()
        log = AuditLog(
            case_id      = case_id,
            action       = "forensic_web_capture",
            performed_by = investigator,
            target_value = url,
            evidence_hash= sha256_hash,
            notes        = "Full page screenshot, HTML source, metadata and chain of custody captured",
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
