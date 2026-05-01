"""
YouTube Collector — Phase 2
Collects public video metadata, comments and channel info using YouTube Data API v3.
All collected data is hashed with both SHA-256 and MD5 for forensic integrity.
Satisfies: Objective 2 — social media acquisition with metadata.

Free tier: 10,000 units/day
- Search: 100 units per request
- Video details: 1 unit per video
- Comments: 1 unit per request
"""

import time
from datetime import datetime
from googleapiclient.discovery import build
from flask import current_app
from app import db
from app.models import SocialPost, AuditLog
from app.utils.hashing import hash_both


def get_youtube_client():
    """Initialise YouTube Data API v3 client."""
    return build("youtube", "v3",
                 developerKey=current_app.config["YOUTUBE_API_KEY"])


def _save_video(case_id: int, video_data: dict) -> SocialPost:
    """
    Save a YouTube video as a SocialPost.
    Generates both SHA-256 and MD5 hashes for evidence integrity.
    """
    existing = SocialPost.query.filter_by(
        case_id  = case_id,
        platform = "youtube",
        post_id  = video_data["post_id"]
    ).first()

    hashes = hash_both(video_data)

    if existing:
        existing.likes            = video_data.get("likes", 0)
        existing.comments_count   = video_data.get("comments_count", 0)
        existing.evidence_hash    = hashes["sha256"]
        existing.evidence_hash_md5= hashes["md5"]
        db.session.commit()
        return existing

    post = SocialPost(
        case_id           = case_id,
        platform          = "youtube",
        post_id           = video_data["post_id"],
        author            = video_data.get("author"),
        content           = video_data.get("content"),
        url               = video_data.get("url"),
        post_type         = video_data.get("post_type", "video"),
        likes             = video_data.get("likes", 0),
        comments_count    = video_data.get("comments_count", 0),
        posted_at         = video_data.get("posted_at"),
        evidence_hash     = hashes["sha256"],
        evidence_hash_md5 = hashes["md5"],
    )
    db.session.add(post)
    db.session.commit()
    return post


def collect_channel_videos(case_id: int, channel_name: str, investigator: str,
                           max_results: int = 25) -> dict:
    """
    Collect public videos from a YouTube channel by channel name or ID.

    Args:
        case_id:      ID of the investigation case
        channel_name: YouTube channel name or channel ID
        investigator: Name of investigator
        max_results:  Number of videos to collect (max 50 per request)
    """
    youtube = get_youtube_client()
    collected = 0
    errors = []

    try:
        # Search for the channel
        channel_response = youtube.search().list(
            q            = channel_name,
            type         = "channel",
            part         = "snippet",
            maxResults   = 1,
        ).execute()

        if not channel_response.get("items"):
            return {"success": False, "error": f"Channel '{channel_name}' not found", "collected": 0}

        channel_id = channel_response["items"][0]["snippet"]["channelId"]
        actual_channel_name = channel_response["items"][0]["snippet"]["channelTitle"]

        # Get videos from channel
        videos_response = youtube.search().list(
            channelId  = channel_id,
            type       = "video",
            part       = "snippet",
            maxResults = min(max_results, 50),
            order      = "date",
        ).execute()

        video_ids = [item["id"]["videoId"] for item in videos_response.get("items", [])]

        if not video_ids:
            return {"success": False, "error": "No videos found for this channel", "collected": 0}

        # Get detailed stats for each video
        stats_response = youtube.videos().list(
            id   = ",".join(video_ids),
            part = "snippet,statistics",
        ).execute()

        for video in stats_response.get("items", []):
            try:
                snippet    = video.get("snippet", {})
                statistics = video.get("statistics", {})

                posted_at = None
                if snippet.get("publishedAt"):
                    posted_at = datetime.fromisoformat(
                        snippet["publishedAt"].replace("Z", "+00:00")
                    )

                video_data = {
                    "post_id":        video["id"],
                    "author":         actual_channel_name,
                    "content":        snippet.get("title", "") + "\n\n" + snippet.get("description", ""),
                    "url":            f"https://www.youtube.com/watch?v={video['id']}",
                    "post_type":      "video",
                    "likes":          int(statistics.get("likeCount", 0)),
                    "comments_count": int(statistics.get("commentCount", 0)),
                    "posted_at":      posted_at.isoformat() if posted_at else None,
                }
                _save_video(case_id, video_data)
                collected += 1
                time.sleep(0.2)
            except Exception as e:
                errors.append(str(e))

    except Exception as e:
        return {"success": False, "error": str(e), "collected": collected}

    _log_audit(case_id, investigator, "youtube_channel_collection",
               channel_name, collected)

    return {
        "success":   True,
        "platform":  "youtube",
        "target":    channel_name,
        "collected": collected,
        "errors":    errors,
    }


def collect_video_comments(case_id: int, video_url: str, investigator: str,
                           max_results: int = 100) -> dict:
    """
    Collect public comments from a specific YouTube video.

    Args:
        case_id:    ID of the investigation case
        video_url:  Full YouTube video URL or video ID
        investigator: Name of investigator
        max_results: Max comments to collect
    """
    youtube   = get_youtube_client()
    collected = 0
    errors    = []

    # Extract video ID from URL
    video_id = _extract_video_id(video_url)
    if not video_id:
        return {"success": False, "error": "Invalid YouTube URL or video ID", "collected": 0}

    try:
        # Get video details first
        video_response = youtube.videos().list(
            id   = video_id,
            part = "snippet",
        ).execute()

        video_title = "Unknown"
        channel_name = "Unknown"
        if video_response.get("items"):
            video_title  = video_response["items"][0]["snippet"]["title"]
            channel_name = video_response["items"][0]["snippet"]["channelTitle"]

        # Collect comments
        next_page_token = None
        total_collected = 0

        while total_collected < max_results:
            batch_size = min(100, max_results - total_collected)

            response = youtube.commentThreads().list(
                videoId          = video_id,
                part             = "snippet",
                maxResults       = batch_size,
                pageToken        = next_page_token,
                textFormat       = "plainText",
                order            = "time",
            ).execute()

            for item in response.get("items", []):
                try:
                    comment  = item["snippet"]["topLevelComment"]["snippet"]
                    posted_at = None
                    if comment.get("publishedAt"):
                        posted_at = datetime.fromisoformat(
                            comment["publishedAt"].replace("Z", "+00:00")
                        )

                    comment_data = {
                        "post_id":   item["id"],
                        "author":    comment.get("authorDisplayName", "Unknown"),
                        "content":   comment.get("textDisplay", ""),
                        "url":       f"https://www.youtube.com/watch?v={video_id}",
                        "post_type": "comment",
                        "likes":     comment.get("likeCount", 0),
                        "posted_at": posted_at.isoformat() if posted_at else None,
                    }
                    _save_video(case_id, comment_data)
                    collected += 1
                    total_collected += 1
                    time.sleep(0.1)
                except Exception as e:
                    errors.append(str(e))

            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break

    except Exception as e:
        return {"success": False, "error": str(e), "collected": collected}

    _log_audit(case_id, investigator, "youtube_comment_collection",
               video_url, collected)

    return {
        "success":   True,
        "platform":  "youtube",
        "target":    video_url,
        "collected": collected,
        "errors":    errors,
    }


def collect_keyword_videos(case_id: int, keyword: str, investigator: str,
                           max_results: int = 25) -> dict:
    """Search YouTube for videos matching a keyword."""
    youtube   = get_youtube_client()
    collected = 0
    errors    = []

    try:
        search_response = youtube.search().list(
            q          = keyword,
            type       = "video",
            part       = "snippet",
            maxResults = min(max_results, 50),
            order      = "date",
        ).execute()

        video_ids = [item["id"]["videoId"] for item in search_response.get("items", [])]

        if video_ids:
            stats_response = youtube.videos().list(
                id   = ",".join(video_ids),
                part = "snippet,statistics",
            ).execute()

            for video in stats_response.get("items", []):
                try:
                    snippet    = video.get("snippet", {})
                    statistics = video.get("statistics", {})
                    posted_at  = None
                    if snippet.get("publishedAt"):
                        posted_at = datetime.fromisoformat(
                            snippet["publishedAt"].replace("Z", "+00:00")
                        )

                    video_data = {
                        "post_id":        video["id"],
                        "author":         snippet.get("channelTitle", "Unknown"),
                        "content":        snippet.get("title", "") + "\n\n" + snippet.get("description", ""),
                        "url":            f"https://www.youtube.com/watch?v={video['id']}",
                        "post_type":      "video",
                        "likes":          int(statistics.get("likeCount", 0)),
                        "comments_count": int(statistics.get("commentCount", 0)),
                        "posted_at":      posted_at.isoformat() if posted_at else None,
                    }
                    _save_video(case_id, video_data)
                    collected += 1
                    time.sleep(0.2)
                except Exception as e:
                    errors.append(str(e))

    except Exception as e:
        return {"success": False, "error": str(e), "collected": collected}

    _log_audit(case_id, investigator, "youtube_keyword_collection",
               f"keyword:{keyword}", collected)

    return {
        "success":   True,
        "platform":  "youtube",
        "target":    keyword,
        "collected": collected,
        "errors":    errors,
    }


def _extract_video_id(url: str) -> str:
    """Extract video ID from a YouTube URL or return as-is if already an ID."""
    if "youtube.com/watch?v=" in url:
        return url.split("v=")[1].split("&")[0]
    elif "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0]
    elif len(url) == 11:  # Direct video ID
        return url
    return None


def _log_audit(case_id, investigator, action, target, count):
    try:
        db.session.rollback()
        log = AuditLog(
            case_id      = case_id,
            action       = action,
            performed_by = investigator,
            target_value = target,
            record_count = count,
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
