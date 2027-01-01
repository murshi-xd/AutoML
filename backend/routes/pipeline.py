from flask import Blueprint, jsonify, request

from controllers.pipeline_controller import PipelineController
from utils.auth import current_user_id

pipeline_bp = Blueprint("pipeline", __name__)


@pipeline_bp.route("/run_pipeline", methods=["POST"])
def run_pipeline_route():
    data = request.get_json()
    params = data.get("params", {})
    params.setdefault("outlier_strategy", "iqr")
    params.setdefault("outlier_method", "remove")
    params.setdefault("outlier_threshold", 3.0)
    return PipelineController.run_pipeline(current_user_id(), data.get("dataset_id"), params)


@pipeline_bp.route("/list_experiments", methods=["GET"])
def list_experiments_route():
    return PipelineController.list_experiments(current_user_id())


@pipeline_bp.route("/list_runs/<string:experiment_id>", methods=["GET"])
def list_runs_route(experiment_id):
    return PipelineController.list_runs(experiment_id, current_user_id())


@pipeline_bp.route("/list_all_runs", methods=["GET"])
def list_all_runs_route():
    return PipelineController.list_all_runs(current_user_id())


@pipeline_bp.route("/experiment_info/<string:run_id>", methods=["GET"])
def experiment_info_route(run_id):
    return PipelineController.get_experiment_info(run_id, current_user_id())


@pipeline_bp.route("/run_by_id/<string:run_id>", methods=["GET"])
def run_by_id_route(run_id):
    return PipelineController.get_run_by_id(run_id, current_user_id())
