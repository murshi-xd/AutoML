import logging
import os
import uuid
from datetime import datetime

from flask import jsonify

from controllers.dataset_controller import DatasetController
from core.pipelines.training_pipeline import ml_pipeline
from utils.db import Database

logger = logging.getLogger(__name__)

PIPELINE_PARAMS = (
    "feature_strategy",
    "missing_value_feature_strategy",
    "feature_columns",
    "outlier_column",
    "outlier_strategy",
    "outlier_method",
    "outlier_threshold",
    "target_column",
)


def get_tracking_uri(file_path):
    """Each user's MLflow runs are stored next to their datasets."""
    runs_directory = os.path.join(os.path.dirname(os.path.dirname(file_path)), "runs")
    os.makedirs(runs_directory, exist_ok=True)
    return f"file://{os.path.abspath(runs_directory)}"


class PipelineController:

    @staticmethod
    def run_pipeline(user_id, dataset_id, params):
        dataset = DatasetController.get_dataset_details(dataset_id, user_id)
        if not dataset or "processed_file_path" not in dataset:
            return jsonify({"message": "Dataset not found", "status": "error"}), 404

        file_path = dataset["processed_file_path"]
        pipeline_params = {name: params.get(name) for name in PIPELINE_PARAMS}
        run_id = str(uuid.uuid4())
        runs = Database.get_collection("pipeline_runs")
        runs.insert_one({
            "_id": run_id,
            "user_id": user_id,
            "dataset_id": dataset_id,
            "params": pipeline_params,
            "start_time": datetime.utcnow(),
            "status": "running",
        })

        try:
            pipeline_run = ml_pipeline(
                file_path=file_path,
                mlflow_tracking_uri=get_tracking_uri(file_path),
                experiment_name=f"user_{user_id}_experiments",
                run_id=run_id,
                **pipeline_params,
            )
        except Exception as e:
            logger.exception("Pipeline run %s failed", run_id)
            runs.update_one({"_id": run_id}, {"$set": {
                "status": "failed", "error": str(e), "end_time": datetime.utcnow(),
            }})
            return jsonify({"message": f"Failed to run pipeline: {e}", "status": "error"}), 500

        status = str(pipeline_run.status.value)
        runs.update_one({"_id": run_id}, {"$set": {"status": status, "end_time": datetime.utcnow()}})
        return jsonify({"message": "Pipeline finished.", "run_id": run_id, "status": status}), 200

    @staticmethod
    def list_experiments(user_id):
        # Newest run first, so the first run seen for each experiment is the latest
        runs = Database.get_collection("pipeline_runs").find(
            {"user_id": user_id, "mlflow_experiment_id": {"$exists": True}}
        ).sort("end_time", -1)

        experiments = {}
        for run in runs:
            experiment_id = run["mlflow_experiment_id"]
            if experiment_id not in experiments:
                dataset = DatasetController.get_dataset_details(run.get("dataset_id"), user_id)
                experiments[experiment_id] = {
                    "mlflow_experiment_id": experiment_id,
                    "dataset_custom_name": dataset.get("custom_name") if dataset else None,
                    "end_time": run.get("end_time"),
                }
        return jsonify(list(experiments.values())), 200

    @staticmethod
    def list_all_runs(user_id):
        runs = Database.get_collection("pipeline_runs").find(
            {"user_id": user_id},
            {"mlflow_run_id": 1, "mlflow_experiment_id": 1, "status": 1, "end_time": 1, "_id": 0},
        )
        return jsonify(list(runs)), 200

    @staticmethod
    def list_runs(experiment_id, user_id):
        runs = Database.get_collection("pipeline_runs").find(
            {"mlflow_experiment_id": experiment_id, "user_id": user_id},
            {"mlflow_run_id": 1, "status": 1, "end_time": 1, "_id": 0},
        )
        return jsonify(list(runs)), 200

    @staticmethod
    def get_experiment_info(run_id, user_id):
        run = Database.get_collection("pipeline_runs").find_one(
            {"mlflow_run_id": run_id, "user_id": user_id}
        )
        if not run:
            return jsonify({"error": "Run not found"}), 404
        return jsonify({
            "mlflow_run_id": run.get("mlflow_run_id"),
            "start_time": run.get("start_time"),
            "end_time": run.get("end_time"),
            "metrics": run.get("mlflow_metrics"),
            "params": run.get("params"),
            "status": run.get("status"),
        }), 200

    @staticmethod
    def get_run_by_id(run_id, user_id):
        run = Database.get_collection("pipeline_runs").find_one({"_id": run_id, "user_id": user_id})
        if not run:
            return jsonify({"error": "Run not found"}), 404
        return jsonify(run), 200
