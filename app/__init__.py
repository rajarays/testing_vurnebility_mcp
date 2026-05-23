import os

from dotenv import load_dotenv
from flask import Flask

from app.models import db
from app.routes import bp


def create_app(test_config=None):
    load_dotenv()

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///mcp_quality.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        CACHE_TTL_HOURS=int(os.getenv("CACHE_TTL_HOURS", "24")),
        MIN_STARS=int(os.getenv("MIN_STARS", "10")),
        REPO_CACHE_DIR=os.getenv("REPO_CACHE_DIR", ".repo_cache"),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app
