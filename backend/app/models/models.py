from datetime import datetime
from app import db


# ─────────────────────────────────────────────────────────────
# TABLE 1 — Cases
# One row per investigation. Every other table links back here.
# ─────────────────────────────────────────────────────────────
class Case(db.Model):
    __tablename__ = "cases"

    id             = db.Column(db.Integer, primary_key=True)
    title          = db.Column(db.String(255), nullable=False)
    description    = db.Column(db.Text)
    investigator   = db.Column(db.String(255), nullable=False)
    status         = db.Column(db.String(50), default="active")   # active | closed
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at     = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    targets        = db.relationship("Target",      backref="case", lazy=True, cascade="all, delete-orphan")
    posts          = db.relationship("SocialPost",  backref="case", lazy=True, cascade="all, delete-orphan")
    osint_results  = db.relationship("OSINTResult", backref="case", lazy=True, cascade="all, delete-orphan")
    ai_analyses    = db.relationship("AIAnalysis",  backref="case", lazy=True, cascade="all, delete-orphan")
    reports        = db.relationship("Report",      backref="case", lazy=True, cascade="all, delete-orphan")
    audit_logs     = db.relationship("AuditLog",    backref="case", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id":           self.id,
            "title":        self.title,
            "description":  self.description,
            "investigator": self.investigator,
            "status":       self.status,
            "created_at":   self.created_at.isoformat(),
            "updated_at":   self.updated_at.isoformat(),
        }


# ─────────────────────────────────────────────────────────────
# TABLE 2 — Targets
# The person/entity being investigated in a case.
# ─────────────────────────────────────────────────────────────
class Target(db.Model):
    __tablename__ = "targets"

    id           = db.Column(db.Integer, primary_key=True)
    case_id      = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    name         = db.Column(db.String(255))
    username     = db.Column(db.String(255))
    email        = db.Column(db.String(255))
    phone        = db.Column(db.String(50))
    domain       = db.Column(db.String(255))
    ip_address   = db.Column(db.String(50))
    notes        = db.Column(db.Text)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":         self.id,
            "case_id":    self.case_id,
            "name":       self.name,
            "username":   self.username,
            "email":      self.email,
            "phone":      self.phone,
            "domain":     self.domain,
            "ip_address": self.ip_address,
            "notes":      self.notes,
            "created_at": self.created_at.isoformat(),
        }


# ─────────────────────────────────────────────────────────────
# TABLE 3 — SocialPosts
# Every post/tweet/comment/video collected from social media.
# ─────────────────────────────────────────────────────────────
class SocialPost(db.Model):
    __tablename__ = "social_posts"

    id               = db.Column(db.Integer, primary_key=True)
    case_id          = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    platform         = db.Column(db.String(50), nullable=False)   # reddit | twitter | youtube
    post_id          = db.Column(db.String(255))                  # original ID from platform
    author           = db.Column(db.String(255))
    content          = db.Column(db.Text)
    url              = db.Column(db.Text)
    post_type        = db.Column(db.String(50))                   # post | comment | tweet | video
    likes            = db.Column(db.Integer, default=0)
    shares           = db.Column(db.Integer, default=0)
    comments_count   = db.Column(db.Integer, default=0)
    posted_at        = db.Column(db.DateTime)                     # original post timestamp
    collected_at     = db.Column(db.DateTime, default=datetime.utcnow)
    evidence_hash     = db.Column(db.String(64))    # SHA-256 (primary forensic hash)
    evidence_hash_md5 = db.Column(db.String(32))    # MD5 (secondary, legacy forensic tools)

    # Relationships
    media_files  = db.relationship("MediaFile", backref="post", lazy=True, cascade="all, delete-orphan")
    ai_analysis  = db.relationship("AIAnalysis", backref="post", lazy=True)

    def to_dict(self):
        return {
            "id":             self.id,
            "case_id":        self.case_id,
            "platform":       self.platform,
            "post_id":        self.post_id,
            "author":         self.author,
            "content":        self.content,
            "url":            self.url,
            "post_type":      self.post_type,
            "likes":          self.likes,
            "shares":         self.shares,
            "comments_count": self.comments_count,
            "posted_at":      self.posted_at.isoformat() if self.posted_at else None,
            "collected_at":   self.collected_at.isoformat(),
            "evidence_hash":  self.evidence_hash,
        }


# ─────────────────────────────────────────────────────────────
# TABLE 4 — MediaFiles
# Images/videos collected and their EXIF metadata.
# ─────────────────────────────────────────────────────────────
class MediaFile(db.Model):
    __tablename__ = "media_files"

    id             = db.Column(db.Integer, primary_key=True)
    post_id        = db.Column(db.Integer, db.ForeignKey("social_posts.id"), nullable=False)
    file_path      = db.Column(db.Text)
    file_type      = db.Column(db.String(50))         # image | video
    file_size         = db.Column(db.Integer)         # bytes
    evidence_hash     = db.Column(db.String(64))      # SHA-256
    evidence_hash_md5 = db.Column(db.String(32))      # MD5
    # EXIF data
    gps_latitude   = db.Column(db.Float)
    gps_longitude  = db.Column(db.Float)
    device_make    = db.Column(db.String(100))
    device_model   = db.Column(db.String(100))
    captured_at    = db.Column(db.DateTime)
    raw_exif       = db.Column(db.JSON)               # full EXIF as JSON
    collected_at   = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":            self.id,
            "post_id":       self.post_id,
            "file_type":     self.file_type,
            "file_size":     self.file_size,
            "evidence_hash": self.evidence_hash,
            "gps_latitude":  self.gps_latitude,
            "gps_longitude": self.gps_longitude,
            "device_make":   self.device_make,
            "device_model":  self.device_model,
            "captured_at":   self.captured_at.isoformat() if self.captured_at else None,
            "raw_exif":      self.raw_exif,
        }


# ─────────────────────────────────────────────────────────────
# TABLE 5 — OSINTResults
# Results from email, domain, IP, phone, threat lookups.
# ─────────────────────────────────────────────────────────────
class OSINTResult(db.Model):
    __tablename__ = "osint_results"

    id            = db.Column(db.Integer, primary_key=True)
    case_id       = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    lookup_type   = db.Column(db.String(50), nullable=False)  # email|domain|ip|phone|threat
    query         = db.Column(db.String(255), nullable=False) # the value looked up
    result_data   = db.Column(db.JSON)                        # full API response as JSON
    summary       = db.Column(db.Text)                        # human readable summary
    evidence_hash     = db.Column(db.String(64))   # SHA-256
    evidence_hash_md5 = db.Column(db.String(32))   # MD5
    queried_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":            self.id,
            "case_id":       self.case_id,
            "lookup_type":   self.lookup_type,
            "query":         self.query,
            "result_data":   self.result_data,
            "summary":       self.summary,
            "evidence_hash": self.evidence_hash,
            "queried_at":    self.queried_at.isoformat(),
        }


# ─────────────────────────────────────────────────────────────
# TABLE 6 — AIAnalysis
# Sentiment, anomaly, NER results per post.
# ─────────────────────────────────────────────────────────────
class AIAnalysis(db.Model):
    __tablename__ = "ai_analyses"

    id                  = db.Column(db.Integer, primary_key=True)
    case_id             = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    post_id             = db.Column(db.Integer, db.ForeignKey("social_posts.id"), nullable=True)
    analysis_type       = db.Column(db.String(50))   # sentiment | anomaly | ner | correlation
    # Sentiment fields
    sentiment_label     = db.Column(db.String(20))   # positive | negative | neutral
    sentiment_score     = db.Column(db.Float)
    # Anomaly fields
    is_anomaly          = db.Column(db.Boolean, default=False)
    anomaly_score       = db.Column(db.Float)
    anomaly_reason      = db.Column(db.Text)
    # NER fields
    entities_found      = db.Column(db.JSON)          # list of {text, label} dicts
    # Full results
    raw_result          = db.Column(db.JSON)
    analysed_at         = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":               self.id,
            "case_id":          self.case_id,
            "post_id":          self.post_id,
            "analysis_type":    self.analysis_type,
            "sentiment_label":  self.sentiment_label,
            "sentiment_score":  self.sentiment_score,
            "is_anomaly":       self.is_anomaly,
            "anomaly_score":    self.anomaly_score,
            "anomaly_reason":   self.anomaly_reason,
            "entities_found":   self.entities_found,
            "raw_result":       self.raw_result,
            "analysed_at":      self.analysed_at.isoformat(),
        }


# ─────────────────────────────────────────────────────────────
# TABLE 7 — Entities
# Unique entities extracted by NER across a case.
# ─────────────────────────────────────────────────────────────
class Entity(db.Model):
    __tablename__ = "entities"

    id           = db.Column(db.Integer, primary_key=True)
    case_id      = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    entity_text  = db.Column(db.String(500), nullable=False)
    entity_type  = db.Column(db.String(50))   # PERSON | ORG | GPE | URL | EMAIL | IP
    source       = db.Column(db.String(50))   # which platform/lookup it came from
    frequency    = db.Column(db.Integer, default=1)
    first_seen   = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    links_from   = db.relationship("EntityLink", foreign_keys="EntityLink.source_entity_id",
                                   backref="source_entity", lazy=True)
    links_to     = db.relationship("EntityLink", foreign_keys="EntityLink.target_entity_id",
                                   backref="target_entity", lazy=True)

    def to_dict(self):
        return {
            "id":          self.id,
            "case_id":     self.case_id,
            "entity_text": self.entity_text,
            "entity_type": self.entity_type,
            "source":      self.source,
            "frequency":   self.frequency,
            "first_seen":  self.first_seen.isoformat(),
        }


# ─────────────────────────────────────────────────────────────
# TABLE 8 — EntityLinks
# Connections between entities for the correlation graph.
# ─────────────────────────────────────────────────────────────
class EntityLink(db.Model):
    __tablename__ = "entity_links"

    id                 = db.Column(db.Integer, primary_key=True)
    case_id            = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    source_entity_id   = db.Column(db.Integer, db.ForeignKey("entities.id"), nullable=False)
    target_entity_id   = db.Column(db.Integer, db.ForeignKey("entities.id"), nullable=False)
    relationship_type  = db.Column(db.String(100))  # e.g. "mentioned_together", "same_post"
    weight             = db.Column(db.Integer, default=1)  # how many times co-occurred
    created_at         = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":                self.id,
            "case_id":           self.case_id,
            "source_entity_id":  self.source_entity_id,
            "target_entity_id":  self.target_entity_id,
            "relationship_type": self.relationship_type,
            "weight":            self.weight,
        }


# ─────────────────────────────────────────────────────────────
# TABLE 9 — Reports
# Generated forensic PDF reports per case.
# ─────────────────────────────────────────────────────────────
class Report(db.Model):
    __tablename__ = "reports"

    id              = db.Column(db.Integer, primary_key=True)
    case_id         = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    file_path       = db.Column(db.Text)
    file_hash       = db.Column(db.String(64))     # SHA-256 of the PDF
    generated_by    = db.Column(db.String(255))
    generated_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":           self.id,
            "case_id":      self.case_id,
            "file_path":    self.file_path,
            "file_hash":    self.file_hash,
            "generated_by": self.generated_by,
            "generated_at": self.generated_at.isoformat(),
        }


# ─────────────────────────────────────────────────────────────
# TABLE 10 — AuditLog
# Chain of custody — every action logged for forensic validity.
# ─────────────────────────────────────────────────────────────
class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id             = db.Column(db.Integer, primary_key=True)
    case_id        = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    action         = db.Column(db.String(255), nullable=False)  # e.g. "collected_reddit_posts"
    performed_by   = db.Column(db.String(255))
    target_value   = db.Column(db.String(500))                  # what was queried
    record_count   = db.Column(db.Integer)                      # how many records affected
    evidence_hash  = db.Column(db.String(64))                   # hash of collected data
    timestamp      = db.Column(db.DateTime, default=datetime.utcnow)
    notes          = db.Column(db.Text)

    def to_dict(self):
        return {
            "id":            self.id,
            "case_id":       self.case_id,
            "action":        self.action,
            "performed_by":  self.performed_by,
            "target_value":  self.target_value,
            "record_count":  self.record_count,
            "evidence_hash": self.evidence_hash,
            "timestamp":     self.timestamp.isoformat(),
            "notes":         self.notes,
        }
