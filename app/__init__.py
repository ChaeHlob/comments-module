import logging
import os
from dotenv import load_dotenv
from flask import Flask
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from .logs import setup_logging
from .db import init_db
from .routes import bp


def create_app(init=True):
    load_dotenv()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.config["RATELIMIT_ENABLED"] = os.getenv("RATELIMIT_ENABLED", "True").lower() == "true"

    Limiter(
        get_remote_address,
        app=app,
        default_limits=["60 per minute"],
        storage_uri="memory://",
    )

    setup_logging()
    if init:
        init_db()
    app.register_blueprint(bp)
    logging.getLogger("comments").info("event=service_started")
    return app