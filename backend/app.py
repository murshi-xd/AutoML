# backend/app.py

import os
import sys

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from flask_session import Session

# Lets the pipeline code import its own modules, e.g. `from steps import ...`
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "core"))

load_dotenv()

from routes.auth_routes import auth_bp  # noqa: E402
from routes.config import config_bp  # noqa: E402
from routes.dataset_routes import dataset_bp  # noqa: E402
from routes.eda_routes import eda_bp  # noqa: E402
from routes.pipeline import pipeline_bp  # noqa: E402
from routes.upload_routes import upload_bp  # noqa: E402
from utils.auth import require_login  # noqa: E402
from utils.db import Database  # noqa: E402

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]
app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# Set to true when the app is served over HTTPS
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
Session(app)

CORS(
    app,
    supports_credentials=True,
    origins=[os.environ.get("FRONTEND_URL", "http://localhost:5173")],
)

app.before_request(require_login)


@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "OK", "message": "AutoML backend running"}), 200


for blueprint in (auth_bp, config_bp, dataset_bp, eda_bp, pipeline_bp, upload_bp):
    app.register_blueprint(blueprint)

if __name__ == "__main__":
    Database.connect()
    app.run(
        # Debug mode lets anyone who can reach the server run code, so it is off by default
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", 5004)),
    )
