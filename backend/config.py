import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/osint_fyp"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # File paths
    REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
    EVIDENCE_DIR = os.path.join(os.path.dirname(__file__), "..", "evidence")

    # API Keys
    TWITTER_BEARER_TOKEN  = os.getenv("TWITTER_BEARER_TOKEN")
    REDDIT_CLIENT_ID      = os.getenv("REDDIT_CLIENT_ID")
    REDDIT_CLIENT_SECRET  = os.getenv("REDDIT_CLIENT_SECRET")
    REDDIT_USER_AGENT     = os.getenv("REDDIT_USER_AGENT", "osint-fyp/1.0")
    YOUTUBE_API_KEY       = os.getenv("YOUTUBE_API_KEY")
    HUNTER_API_KEY        = os.getenv("HUNTER_API_KEY")
    SHODAN_API_KEY        = os.getenv("SHODAN_API_KEY")
    IPINFO_TOKEN          = os.getenv("IPINFO_TOKEN")
    VIRUSTOTAL_API_KEY    = os.getenv("VIRUSTOTAL_API_KEY")
    NUMVERIFY_API_KEY     = os.getenv("NUMVERIFY_API_KEY")
