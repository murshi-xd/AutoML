import os
import sys
import tempfile
from pathlib import Path

import mongomock
import pytest
from bson import ObjectId

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

# Keep test runs away from real settings, databases and ZenML projects
WORKDIR = tempfile.mkdtemp(prefix="automl-tests-")
os.chdir(WORKDIR)
os.environ.update({
    "FLASK_SECRET_KEY": "test",
    "MONGO_URI": "mongodb://unused",
    "DATABASE_NAME": "automl_test",
    "ZENML_CONFIG_PATH": os.path.join(WORKDIR, "zenml"),
    "ZENML_ANALYTICS_OPT_IN": "false",
    "AUTO_OPEN_DASHBOARD": "false",
})

from utils.db import Database  # noqa: E402


@pytest.fixture
def db():
    Database._client = mongomock.MongoClient()
    Database._db = Database._client["automl_test"]
    return Database._db


@pytest.fixture
def login(db):
    """Returns a function that creates a test client logged in as a new user."""
    from app import app

    def _login():
        client = app.test_client()
        client.user_id = str(ObjectId())
        with client.session_transaction() as session:
            session["user"] = {"_id": client.user_id, "name": "Test"}
        return client

    return _login
