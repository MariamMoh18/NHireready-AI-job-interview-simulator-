import os
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_smorest import Api
from dotenv import load_dotenv
from flask_marshmallow import Marshmallow

from .models import db, TokenBlocklist

load_dotenv()

ma = Marshmallow()


def create_app():
    app = Flask(__name__, instance_relative_config=True)

    # Load Config Class
    app.config.from_object("app.config.Config")

    # -------------------------
    # EXTENSIONS
    # -------------------------
    CORS(app)
    db.init_app(app)
    ma.init_app(app)
    Migrate(app, db)

    jwt = JWTManager(app)
    api = Api(app)

    # -------------------------
    # JWT BLOCKLIST
    # -------------------------
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload["jti"]

        return (
            db.session.query(TokenBlocklist.id)
            .filter_by(jti=jti)
            .first()
            is not None
        )

    # -------------------------
    # BLUEPRINTS
    # -------------------------
    from .routes.auth import auth_bp
    from .routes.dashboard import dashboard_bp
    from .routes.progress import progress_bp
    from .routes.reports import reports_bp
    from .routes.sessions import sessions_bp
    from .routes.jobs import jobs_bp

    api.register_blueprint(auth_bp)
    api.register_blueprint(dashboard_bp)
    api.register_blueprint(progress_bp)
    api.register_blueprint(reports_bp)
    api.register_blueprint(sessions_bp)
    api.register_blueprint(jobs_bp)

    # -------------------------
    # BASIC ROUTES
    # -------------------------
    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.route("/")
    def home():
        return "Interview Simulator Server Running!"

    return app
