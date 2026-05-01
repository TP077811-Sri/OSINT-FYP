"""
Twitter/X Collector — Phase 2
Collects public tweets and user profile info using Tweepy v4 (API v2).
All collected data is hashed with both SHA-256 and MD5 for forensic integrity.
Satisfies: Objective 2 — social media acquisition with metadata.

Note: Free tier allows 1,500 tweets/month read access.
"""

import time
import tweepy
from datetime import datetime, timezone
from flask import current_app
from app import db
from app.models import SocialPost, AuditLog
from app.utils.hashing import hash_both


def get_twitter_client():
    """Initialise Tweepy client using Bearer Token from .env"""
    return tweepy.Client(
        bearer_token    = current_app.config["TWITTER_BEARER_TOKEN"],
        wait_on_rate_limit = True,   # auto-wait when rate limit hit
    )


def _save_tweet(case_id: int, tweet_data: dict) -> SocialPost:
    """
    Save a single tweet to the database.
    Generates both SHA-256 and MD5 hashes for evidence integrity.
    Skips if tweet already exists for this case.
    """
    existing = SocialPost.query.filter_by(
        case_id  = case_id,
        platform = "twitter",
        post_id  = tweet_data["post_id"]
    ).first()

    hashes = hash_both(tweet_data)

    if existing:
        existing.likes            = tweet_data.get("likes", 0)
        existing.shares           = tweet_data.get("shares", 0)
        existing.comments_count   = tweet_data.get("comments_count", 0)
        existing.evidence_hash    = hashes["sha256"]
        existing.evidence_hash_md5= hashes["md5"]
        db.session.commit()
        return existing

    post = SocialPost(
        case_id           = case_id,
        platform          = "twitter",
        post_id           = tweet_data["post_id"],
        author            = tweet_data.get("author"),
        content           = tweet_data.get("content"),
        url               = tweet_data.get("url"),
        post_type         = "tweet",
        likes             = tweet_data.get("likes", 0),
        shares            = tweet_data.get("shares", 0),
        comments_count    = tweet_data.get("comments_count", 0),
        posted_at         = tweet_data.get("posted_at"),
        evidence_hash     = hashes["sha256"],
        evidence_hash_md5 = hashes["md5"],
    )
    db.session.add(post)
    db.session.commit()
    return post


def collect_user_tweets(case_id: int, username: str, investigator: str,
                        max_results: int = 100) -> dict:
    """
    Collect public tweets from a Twitter user's timeline.

    Args:
        case_id:      ID of the investigation case
        username:     Twitter username (without @)
        investigator: Name of investigator running the collection
        max_results:  Number of tweets to collect (10-100 per request on free tier)
    """
    client = get_twitter_client()
    collected = 0
    errors = []

    try:
        # Get user ID from username
        user_response = client.get_user(
            username = username,
            user_fields = ["name", "description", "public_metrics", "created_at"]
        )

        if not user_response.data:
            return {"success": False, "error": f"User @{username} not found", "collected": 0}

        user_id = user_response.data.id

        # Collect tweets
        tweets = client.get_users_tweets(
            id          = user_id,
            max_results = min(max_results, 100),
            tweet_fields = ["created_at", "public_metrics", "text", "author_id"],
        )

        if tweets.data:
            for tweet in tweets.data:
                try:
                    metrics = tweet.public_metrics or {}
                    tweet_data = {
                        "post_id":        str(tweet.id),
                        "author":         username,
                        "content":        tweet.text,
                        "url":            f"https://twitter.com/{username}/status/{tweet.id}",
                        "likes":          metrics.get("like_count", 0),
                        "shares":         metrics.get("retweet_count", 0),
                        "comments_count": metrics.get("reply_count", 0),
                        "posted_at":      tweet.created_at,
                    }
                    _save_tweet(case_id, tweet_data)
                    collected += 1
                    time.sleep(0.3)
                except Exception as e:
                    errors.append(str(e))

    except tweepy.TooManyRequests:
        return {"success": False, "error": "Twitter rate limit reached. Try again later.", "collected": collected}
    except Exception as e:
        return {"success": False, "error": str(e), "collected": collected}

    _log_audit(case_id, investigator, "twitter_user_collection",
               f"@{username}", collected)

    return {
        "success":   True,
        "platform":  "twitter",
        "target":    f"@{username}",
        "collected": collected,
        "errors":    errors,
    }


def collect_keyword_tweets(case_id: int, keyword: str, investigator: str,
                           max_results: int = 100) -> dict:
    """
    Collect recent public tweets matching a keyword or hashtag.

    Args:
        case_id:    ID of the investigation case
        keyword:    Search term or hashtag (e.g. "#cybercrime")
        max_results: Number of tweets to collect
    """
    client = get_twitter_client()
    collected = 0
    errors = []

    try:
        # -is:retweet limits to original tweets only
        query = f"{keyword} -is:retweet lang:en"

        tweets = client.search_recent_tweets(
            query        = query,
            max_results  = min(max_results, 100),
            tweet_fields = ["created_at", "public_metrics", "text", "author_id"],
            expansions   = ["author_id"],
            user_fields  = ["username"],
        )

        # Build author lookup
        users = {}
        if tweets.includes and "users" in tweets.includes:
            for user in tweets.includes["users"]:
                users[user.id] = user.username

        if tweets.data:
            for tweet in tweets.data:
                try:
                    metrics  = tweet.public_metrics or {}
                    username = users.get(tweet.author_id, str(tweet.author_id))
                    tweet_data = {
                        "post_id":        str(tweet.id),
                        "author":         username,
                        "content":        tweet.text,
                        "url":            f"https://twitter.com/{username}/status/{tweet.id}",
                        "likes":          metrics.get("like_count", 0),
                        "shares":         metrics.get("retweet_count", 0),
                        "comments_count": metrics.get("reply_count", 0),
                        "posted_at":      tweet.created_at,
                    }
                    _save_tweet(case_id, tweet_data)
                    collected += 1
                    time.sleep(0.3)
                except Exception as e:
                    errors.append(str(e))

    except tweepy.TooManyRequests:
        return {"success": False, "error": "Twitter rate limit reached. Try again later.", "collected": collected}
    except Exception as e:
        return {"success": False, "error": str(e), "collected": collected}

    _log_audit(case_id, investigator, "twitter_keyword_collection",
               f"keyword:{keyword}", collected)

    return {
        "success":   True,
        "platform":  "twitter",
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
