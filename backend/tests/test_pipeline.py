"""Trains on the sample data with real ZenML and MLflow runs. MongoDB is mocked."""
from pathlib import Path

import pytest

SAMPLE = Path(__file__).resolve().parents[2] / "sample_data" / "AmesHousing.csv"
PARAMS = {
    "missing_value_feature_strategy": "mean",
    "feature_strategy": "standard_scaling",
    "feature_columns": ["Gr Liv Area"],
    "outlier_column": "SalePrice",
    "outlier_strategy": "iqr",
    "outlier_method": "cap",
    "target_column": "SalePrice",
}


@pytest.fixture
def trainer(login):
    client = login()
    with open(SAMPLE, "rb") as file:
        assert client.post("/upload_file", data={"file": file}).status_code == 200
    client.dataset_id = client.get("/datasets").get_json()["datasets"][0]["_id"]
    return client


def test_training_run(trainer):
    response = trainer.post("/run_pipeline", json={"dataset_id": trainer.dataset_id, "params": PARAMS})
    body = response.get_json()
    assert response.status_code == 200, body
    assert body["status"] == "completed"

    run = trainer.get(f"/run_by_id/{body['run_id']}").get_json()
    assert run["status"] == "completed"
    assert run["mlflow_metrics"]["test_r2"] > 0.7
    assert trainer.get("/list_experiments").get_json()[0]["dataset_custom_name"]


def test_failed_run_is_recorded(trainer):
    params = {**PARAMS, "target_column": "No such column"}
    response = trainer.post("/run_pipeline", json={"dataset_id": trainer.dataset_id, "params": params})
    assert response.status_code == 500
    assert trainer.get("/list_all_runs").get_json()[0]["status"] == "failed"
