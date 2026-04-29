from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from config import Config

db = SQLAlchemy()
migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)

    # Register blueprints (route modules)
    from app.routes.cases    import cases_bp
    from app.routes.collect  import collect_bp
    from app.routes.osint    import osint_bp
    from app.routes.analyse  import analyse_bp
    from app.routes.reports  import reports_bp

    app.register_blueprint(cases_bp,   url_prefix="/api/cases")
    app.register_blueprint(collect_bp, url_prefix="/api/collect")
    app.register_blueprint(osint_bp,   url_prefix="/api/osint")
    app.register_blueprint(analyse_bp, url_prefix="/api/analyse")
    app.register_blueprint(reports_bp, url_prefix="/api/reports")

    # Health check route
    @app.route("/api/health")
    def health():
        return {"status": "ok", "message": "OSINT FYP API is running"}

    return app
