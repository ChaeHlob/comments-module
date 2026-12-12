import logging
from dotenv import load_dotenv
from flask import Flask
from .logs import setup_logging
from .db import init_db
from .routes import bp


def create_app(init=True):
    load_dotenv()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    setup_logging()
    if init:
        init_db()
    app.register_blueprint(bp)
    logging.getLogger("comments").info("event=service_started")
    return app
