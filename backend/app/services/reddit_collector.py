"""
Reddit Collector — Phase 2
Collects public posts, comments and user profile info using PRAW.
All collected data is hashed with both SHA-256 and MD5 for forensic integrity.
Satisfies: Objective 2 — social media acquisition with metadata.
"""

import time
import praw
import json
from datetime import datetime, timezone
from flask import current_app
from app import db
from app.models import SocialPost, AuditLog
from app.utils.hashing import hash_both


def get_reddit_client():
    """Initialise PRAW Reddit client using credentials from .env"""
    return praw.Reddit(
        client_id     = current_app.config["REDDIT_CLIENT_ID"],
        client_secret = current_app.config["REDDIT_CLIENT_SECRET"],
        user_agent    = current_app.config["REDDIT_USER_AGENT"],
    )


def _save_post(case_id: int, post_data: dict) -> SocialPost:
    """
    Save a single Reddit post to the database.
    Generates both SHA-256 and MD5 hashes for evidence integrity.
    Skips if post already exists for this case (prevents duplicates).
    """
    # Check if already collected
    existing = SocialPost.query.filter_by(
        case_id   = case_id,
        platform  = "reddit",
        post_id   = post_data["post_id"]
    ).first()

    # Generate evidence hashes
    hashes = hash_both(post_data)

    if existing:
        # Update engagement metrics only
        existing.likes          = post_data.get("likes", 0)
        existing.comments_count = post_data.get("comments_count", 0)
        existing.evidence_hash     = hashes["sha256"]
        existing.evidence_hash_md5 = hashes["md5"]
        db.session.commit()
        return existing

    post = SocialPost(
        case_id          = case_id,
        platform         = "reddit",
        post_id          = post_data["post_id"],
        author           = post_data.get("author"),
        content          = post_data.get("content"),
        url              = post_data.get("url"),
        post_type        = post_data.get("post_type", "post"),
        likes            = post_data.get("likes", 0),
        comments_count   = post_data.get("comments_count", 0),
        posted_at        = post_data.get("posted_at"),
        evidence_hash    = hashes["sha256"],
        evidence_hash_md5= hashes["md5"],
    )
    db.session.add(post)
    db.session.commit()
    return post


def collect_user_posts(case_id: int, username: str, investigator: str, limit: int = 50) -> dict:
    """
    Collect public posts from a Reddit user's profile.

    Args:
        case_id:      ID of the investigation case
        username:     Reddit username to collect from (without u/)
        investigator: Name of investigator running the collection
        limit:        Max number of posts to collect (default 50, max 100)

    Returns:
        Summary dict with count and status
    """
    reddit = get_reddit_client()
    collected = 0
    errors = []

    try:
        user = reddit.redditor(username)

        # Collect submissions (posts)
        for submission in user.submissions.new(limit=limit):
            try:
                post_data = {
                    "post_id":    submission.id,
                    "author":     str(submission.author) if submission.author else "[deleted]",
                    "content":    submission.title + ("\n\n" + submission.selftext if submission.selftext else ""),
                    "url":        f"https://reddit.com{submission.permalink}",
                    "post_type":  "post",
                    "likes":      submission.score,
                    "comments_count": submission.num_comments,
                    "posted_at":  datetime.fromtimestamp(submission.created_utc, tz=timezone.utc),
                }
                _save_post(case_id, post_data)
                collected += 1
                time.sleep(0.5)  # respect rate limits
            except Exception as e:
                errors.append(str(e))

        # Collect comments
        for comment in user.comments.new(limit=limit):
            try:
                post_data = {
                    "post_id":   comment.id,
                    "author":    str(comment.author) if comment.author else "[deleted]",
                    "content":   comment.body,
                    "url":       f"https://reddit.com{comment.permalink}",
                    "post_type": "comment",
                    "likes":     comment.score,
                    "comments_count": 0,
                    "posted_at": datetime.fromtimestamp(comment.created_utc, tz=timezone.utc),
                }
                _save_post(case_id, post_data)
                collected += 1
                time.sleep(0.5)
            except Exception as e:
                errors.append(str(e))

    except Exception as e:
        return {"success": False, "error": str(e), "collected": 0}

    # Audit log entry
    _log_audit(case_id, investigator, "reddit_user_collection",
               f"u/{username}", collected)

    return {
        "success":   True,
        "platform":  "reddit",
        "target":    f"u/{username}",
        "collected": collected,
        "errors":    errors,
    }


def collect_keyword_posts(case_id: int, keyword: str, investigator: str,
                          subreddit: str = "all", limit: int = 50) -> dict:
    """
    Collect public posts matching a keyword search.

    Args:
        case_id:    ID of the investigation case
        keyword:    Search term to look for
        subreddit:  Subreddit to search in (default "all" = entire Reddit)
        limit:      Max posts to collect
    """
    reddit = get_reddit_client()
    collected = 0
    errors = []

    try:
        sub = reddit.subreddit(subreddit)

        for submission in sub.search(keyword, limit=limit, sort="new"):
            try:
                post_data = {
                    "post_id":    submission.id,
                    "author":     str(submission.author) if submission.author else "[deleted]",
                    "content":    submission.title + ("\n\n" + submission.selftext if submission.selftext else ""),
                    "url":        f"https://reddit.com{submission.permalink}",
                    "post_type":  "post",
                    "likes":      submission.score,
                    "comments_count": submission.num_comments,
                    "posted_at":  datetime.fromtimestamp(submission.created_utc, tz=timezone.utc),
                }
                _save_post(case_id, post_data)
                collected += 1
                time.sleep(0.5)
            except Exception as e:
                errors.append(str(e))

    except Exception as e:
        return {"success": False, "error": str(e), "collected": 0}

    _log_audit(case_id, investigator, "reddit_keyword_collection",
               f"keyword:{keyword} subreddit:r/{subreddit}", collected)

    return {
        "success":   True,
        "platform":  "reddit",
        "target":    keyword,
        "collected": collected,
        "errors":    errors,
    }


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
